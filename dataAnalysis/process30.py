import pandas as pd

# Read the CSV files
df_90 = pd.read_csv('./results/stack_90/results.csv', sep=';')
df = pd.read_csv('./results/stack_30/results.csv', sep=';')
df_e190 = pd.read_csv('./results/stack_30_e190/results.csv', sep=';')

# Remove rows where page == 4 in e190 dataframe
df_e190 = df_e190[df_e190['page'] != 4]

# Group by the specified columns and pick the row with the lowest bbox_area
df_90_min = df_90.loc[df_90.groupby(['transMetric', 'rotMetric'])['bbox_area'].idxmin()]
df_min = df.loc[df.groupby(['transMetric', 'rotMetric', 'heuristic'])['bbox_area'].idxmin()]
df_e190_min = df_e190.loc[df_e190.groupby(['transMetric', 'rotMetric', 'heuristic'])['bbox_area'].idxmin()]

df_90_min = df_90_min.sort_values(by='bbox_area')
df_min = df_min.sort_values(by='bbox_area')
df_e190_min = df_e190_min.sort_values(by='bbox_area')

# Export to CSV
df_90_min.to_csv('./results/analyze/result_90.csv', index=False, sep=';')
df_min.to_csv('./results/analyze/result.csv', index=False, sep=';')
df_e190_min.to_csv('./results/analyze/result_e190.csv', index=False, sep=';')