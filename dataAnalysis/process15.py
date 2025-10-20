import pandas as pd

# Read the CSV files
df = pd.read_csv('./results/stack_15/results.csv', sep=';', decimal=',')
df_e190 = pd.read_csv('./results/stack_15_e190/results.csv', sep=';', decimal=',')

# Remove rows where page == 4 in e190 dataframe
df_e190 = df_e190[df_e190['page'] != 4]

# Group by the specified columns and pick the row with the lowest bbox_area
df_min = df.loc[df.groupby(['transMetric', 'rotMetric', 'heuristic'])['bbox_area'].idxmin()]
df_e190_min = df_e190.loc[df_e190.groupby(['transMetric', 'rotMetric', 'heuristic'])['bbox_area'].idxmin()]

df_min = df_min.sort_values(by='bbox_area')
df_e190_min = df_e190_min.sort_values(by='bbox_area')

# Export to CSV
df_min.to_csv('./results/analyze/result_15.csv', index=False, sep=';', decimal=',')
df_e190_min.to_csv('./results/analyze/result_e190_15.csv', index=False, sep=';', decimal=',')