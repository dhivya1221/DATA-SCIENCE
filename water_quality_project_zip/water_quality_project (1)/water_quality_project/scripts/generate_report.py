import pandas as pd, os
import matplotlib.pyplot as plt
from .preprocess import compute_basic_stats, prepare_features
def create_report(df):
    os.makedirs('reports/images', exist_ok=True)
    stats = compute_basic_stats(df)
    # correlation heatmap
    corr = df[['pH','turbidity','tds','chlorine','temperature','ec']].corr()
    fig, ax = plt.subplots(figsize=(6,5))
    cax = ax.matshow(corr)
    fig.colorbar(cax)
    ax.set_xticks(range(len(corr.columns)))
    ax.set_xticklabels(corr.columns, rotation=45)
    ax.set_yticks(range(len(corr.columns)))
    ax.set_yticklabels(corr.columns)
    plt.title('Correlation Matrix')
    corr_path = os.path.join('reports','images','corr_heatmap.png')
    plt.savefig(corr_path, bbox_inches='tight')
    plt.close(fig)

    # basic plots
    fig2, ax2 = plt.subplots()
    df['turbidity'].hist(bins=30, ax=ax2)
    ax2.set_title('Turbidity Distribution')
    turb_path = os.path.join('reports','images','turbidity_hist.png')
    fig2.savefig(turb_path)
    plt.close(fig2)

    # save excel report
    rpt_path = os.path.join('reports','water_quality_report.xlsx')
    with pd.ExcelWriter(rpt_path, engine='xlsxwriter') as writer:
        df.describe().to_excel(writer, sheet_name='descriptive_stats')
        corr.to_excel(writer, sheet_name='correlation')
        # add safety summary
        summary = pd.DataFrame([stats])
        summary.to_excel(writer, sheet_name='summary', index=False)
    return rpt_path
