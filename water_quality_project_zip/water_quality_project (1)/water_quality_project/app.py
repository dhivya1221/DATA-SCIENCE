from flask import Flask, render_template, request, redirect, url_for, send_file, flash, jsonify, session
import pandas as pd, numpy as np, os, joblib, json, uuid
from datetime import datetime
from werkzeug.utils import secure_filename
from scripts import preprocess as pre, train_model, generate_report

# Initialize Flask app
app = Flask(__name__)
app.secret_key = 'devkey123'
app.config['UPLOAD_FOLDER'] = os.path.join('data', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Allowed file extensions
ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Default data paths
DEFAULT_DATA_PATH = os.path.join(os.path.dirname(__file__), 'data', 'sample_water_quality.csv')
DATA_PATH = DEFAULT_DATA_PATH  # Will be updated when new data is uploaded
MODEL_PATH = os.path.join(os.path.dirname(__file__), 'models', 'rfc_model.joblib')

# Store the current dataset info
current_dataset = {
    'filename': 'sample_water_quality.csv',
    'upload_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'rows': 0,
    'columns': 0,
    'source_type': 'default'
}

def update_dataset_info(df, filename, source_type='uploaded'):
    """Update the current dataset information"""
    global current_dataset, DATA_PATH
    
    # Save the uploaded file
    if filename and source_type != 'default':
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        new_filename = f"{os.path.splitext(filename)[0]}_{timestamp}{os.path.splitext(filename)[1]}"
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], new_filename)
        df.to_csv(save_path, index=False)
        DATA_PATH = save_path
    
    # Update dataset info
    current_dataset.update({
        'filename': filename if filename else 'sample_water_quality.csv',
        'upload_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'rows': len(df),
        'columns': len(df.columns),
        'source_type': source_type
    })
    
    return current_dataset

@app.route('/manual-input')
def manual_input():
    """Render the manual input page for water quality testing"""
    return render_template('manual_input.html')

@app.route('/')
def index():
    try:
        df = pd.read_csv(DATA_PATH)
        stats = pre.compute_basic_stats(df)
        
        # Update dataset info if not already set
        if current_dataset['rows'] == 0:
            update_dataset_info(df, os.path.basename(DATA_PATH), 'default')
        
        # Check if model exists
        model_exists = os.path.exists(MODEL_PATH)
        
        # Get list of available datasets
        uploaded_files = []
        if os.path.exists(app.config['UPLOAD_FOLDER']):
            uploaded_files = [f for f in os.listdir(app.config['UPLOAD_FOLDER']) 
                           if f.endswith(('.csv', '.xlsx', '.xls'))]
        
        return render_template('index.html', 
                             stats=stats, 
                             model_exists=model_exists,
                             current_dataset=current_dataset,
                             uploaded_files=uploaded_files)
    except Exception as e:
        app.logger.error(f"Error in index route: {str(e)}")
        flash(f"Error loading data: {str(e)}", "danger")
        return render_template('error.html', error=str(e))

@app.route('/train', methods=['POST'])
def train():
    df = pd.read_csv(DATA_PATH)
    model_file = train_model.train_and_save(df)
    flash('Model trained and saved.')
    return redirect(url_for('index'))

@app.route('/predict', methods=['POST'])
def predict():
    # load model and make predictions on dataset, save results
    df = pd.read_csv(DATA_PATH)
    model_file = os.path.join('models','rfc_model.joblib')
    if not os.path.exists(model_file):
        flash('Model not found. Train the model first.')
        return redirect(url_for('index'))
    model = joblib.load(model_file)
    X = pre.prepare_features(df)
    df['pred_safe'] = model.predict(X)
    out_path = os.path.join('data','predictions.csv')
    df.to_csv(out_path, index=False)
    flash('Predictions created and saved to data/predictions.csv')
    return redirect(url_for('index'))

@app.route('/visuals')
def visuals():
    # generate heatmap and other plots (already created by report generator)
    imgs = []
    img_dir = os.path.join('reports','images')
    if os.path.isdir(img_dir):
        imgs = [f'reports/images/{x}' for x in os.listdir(img_dir) if x.endswith('.png')]
    return render_template('visuals.html', images=imgs)

@app.route('/generate_report', methods=['POST'])
def generate_report_route():
    df = pd.read_csv(DATA_PATH)
    rpt_file = generate_report.create_report(df)
    return send_file(rpt_file, as_attachment=True)

@app.route('/upload', methods=['POST'])
def upload_file():
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB max file size
    CHUNK_SIZE = 10000  # Process 10,000 rows at a time
    
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file part'})
    
    file = request.files['file']
    source_type = request.form.get('source_type', 'unknown')
    
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No selected file'})
    
    # Check file size before processing
    file.seek(0, 2)  # Go to end of file
    file_size = file.tell()
    file.seek(0)  # Reset file pointer
    
    if file_size > MAX_FILE_SIZE:
        return jsonify({
            'success': False,
            'error': f'File too large. Maximum size is {MAX_FILE_SIZE/1024/1024:.1f}MB.'
        })
    
    if not allowed_file(file.filename):
        return jsonify({'success': False, 'error': 'File type not allowed'})
    
    try:
        # Define required columns and data types
        use_cols = ['pH', 'turbidity', 'tds', 'chlorine', 'temperature', 'ec', 'unsafe']
        dtype = {
            'pH': np.float32,
            'turbidity': np.float32,
            'tds': np.float32,
            'chlorine': np.float32,
            'temperature': np.float32,
            'ec': np.float32,
            'unsafe': np.int8
        }
        
        # Read file in chunks for better memory management
        chunks = []
        if file.filename.endswith('.csv'):
            reader = pd.read_csv(
                file,
                usecols=use_cols,
                dtype=dtype,
                engine='c',
                chunksize=CHUNK_SIZE,
                encoding_errors='ignore',
                on_bad_lines='warn'
            )
        else:  # For Excel files
            reader = pd.read_excel(
                file,
                usecols=use_cols,
                dtype=dtype,
                chunksize=CHUNK_SIZE
            )
        
        # Process first chunk to validate columns
        first_chunk = next(reader)
        missing_columns = [col for col in use_cols if col not in first_chunk.columns]
        if missing_columns:
            return jsonify({
                'success': False,
                'error': f'Missing required columns: {", ".join(missing_columns)}'
            })
        
        chunks.append(first_chunk)
        
        # Process remaining chunks
        for chunk in reader:
            # Ensure all required columns are present
            if any(col not in chunk.columns for col in use_cols):
                return jsonify({
                    'success': False,
                    'error': 'Inconsistent columns in file'
                })
            chunks.append(chunk)
        
        # Combine chunks into single DataFrame
        df = pd.concat(chunks, ignore_index=True)
        
        # Update dataset info and save the file
        update_dataset_info(df, secure_filename(file.filename), source_type)
        
        # Process predictions in background if model exists and dataset is reasonable size
        if os.path.exists(MODEL_PATH) and len(df) <= 100000:
            from threading import Thread
            
            def predict_in_background():
                try:
                    model = pre.get_cached_model(MODEL_PATH)
                    # Process in chunks to reduce memory usage
                    predictions = []
                    for i in range(0, len(df), CHUNK_SIZE):
                        chunk = df.iloc[i:i + CHUNK_SIZE]
                        X = pre.prepare_features(chunk)
                        predictions.extend(model.predict(X))
                    
                    df['pred_safe'] = predictions
                    df.to_csv(os.path.join('data', 'predictions.csv'), index=False)
                except Exception as e:
                    app.logger.error(f"Background prediction failed: {str(e)}")
            
            # Start prediction in background
            Thread(target=predict_in_background, daemon=True).start()
            message = 'File uploaded successfully. Predictions are being processed in the background.'
        else:
            message = 'File uploaded successfully. No predictions made.'
        
        return jsonify({
            'success': True,
            'message': message,
            'dataset': current_dataset,
            'rows_processed': len(df)
        })
        
    except Exception as e:
        app.logger.error(f"Error processing file: {str(e)}")
        return jsonify({'success': False, 'error': f'Error processing file: {str(e)}'})

@app.route('/predict/parameters', methods=['POST'])
def predict_from_parameters():
    try:
        # Get parameters from request
        data = request.get_json()
        
        # Validate required parameters
        required_params = ['pH', 'turbidity', 'tds', 'chlorine', 'temperature', 'ec']
        if not all(param in data for param in required_params):
            return jsonify({
                'success': False,
                'error': 'Missing required parameters. Required: ' + ', '.join(required_params)
            }), 400
        
        # Create a DataFrame with the input parameters
        input_data = {
            'pH': [float(data['pH'])],
            'turbidity': [float(data['turbidity'])],
            'tds': [float(data['tds'])],
            'chlorine': [float(data['chlorine'])],
            'temperature': [float(data['temperature'])],
            'ec': [float(data['ec'])]
        }
        
        df = pd.DataFrame(input_data)
        
        # Load the model and make prediction
        if os.path.exists(MODEL_PATH):
            model = pre.get_cached_model(MODEL_PATH)
            X = pre.prepare_features(df)
            prediction = model.predict(X)[0]
            
            # Get parameter status (safe/unsafe ranges)
            parameter_status = {
                'pH': {
                    'value': input_data['pH'][0],
                    'safe_range': (6.5, 8.5),
                    'is_safe': 6.5 <= input_data['pH'][0] <= 8.5
                },
                'turbidity': {
                    'value': input_data['turbidity'][0],
                    'safe_range': (0, 5),  # NTU
                    'is_safe': input_data['turbidity'][0] <= 5
                },
                'tds': {
                    'value': input_data['tds'][0],
                    'safe_range': (0, 500),  # mg/L
                    'is_safe': input_data['tds'][0] <= 500
                },
                'chlorine': {
                    'value': input_data['chlorine'][0],
                    'safe_range': (0, 4),  # mg/L
                    'is_safe': input_data['chlorine'][0] <= 4
                },
                'temperature': {
                    'value': input_data['temperature'][0],
                    'safe_range': (0, 25),  # °C
                    'is_safe': input_data['temperature'][0] <= 25
                },
                'ec': {
                    'value': input_data['ec'][0],
                    'safe_range': (0, 1500),  # µS/cm
                    'is_safe': input_data['ec'][0] <= 1500
                }
            }
            
            # Count safe/unsafe parameters
            safe_count = sum(1 for param in parameter_status.values() if param['is_safe'])
            total_params = len(parameter_status)
            
            # Generate water quality summary
            water_quality = {
                'prediction': bool(prediction),
                'prediction_text': 'Safe to drink' if prediction else 'Not safe to drink',
                'parameter_status': parameter_status,
                'safety_score': round((safe_count / total_params) * 100, 1),
                'recommendations': []
            }
            
            # Generate recommendations
            if water_quality['parameter_status']['pH']['is_safe'] == False:
                water_quality['recommendations'].append(
                    f"pH level ({water_quality['parameter_status']['pH']['value']}) is outside the safe range (6.5-8.5). Consider water treatment."
                )
                
            if water_quality['parameter_status']['turbidity']['is_safe'] == False:
                water_quality['recommendations'].append(
                    f"High turbidity detected ({water_quality['parameter_status']['turbidity']['value']} NTU). Consider filtration."
                )
                
            if water_quality['parameter_status']['tds']['is_safe'] == False:
                water_quality['recommendations'].append(
                    f"High TDS level ({water_quality['parameter_status']['tds']['value']} mg/L). Consider reverse osmosis."
                )
            
            return jsonify({
                'success': True,
                'water_quality': water_quality
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Prediction model not available'
            }), 500
            
    except Exception as e:
        app.logger.error(f"Error in parameter prediction: {str(e)}")
        return jsonify({
            'success': False,
            'error': f"Error processing parameters: {str(e)}"
        }), 500

@app.route('/dataset/current', methods=['GET'])
def get_current_dataset():
    """API endpoint to get current dataset information"""
    return jsonify({
        'success': True,
        'dataset': current_dataset
    })

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('error.html', error='Page not found'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('error.html', error='Internal server error'), 500

if __name__ == '__main__':
    # Ensure required directories exist
    os.makedirs('models', exist_ok=True)
    os.makedirs('reports/images', exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Initialize with default dataset
    try:
        df = pd.read_csv(DATA_PATH)
        update_dataset_info(df, os.path.basename(DATA_PATH), 'default')
    except Exception as e:
        app.logger.error(f"Error initializing default dataset: {str(e)}")
    
    # Run the app on all network interfaces and port 8080
    app.run(host='0.0.0.0', port=8080, debug=True)
