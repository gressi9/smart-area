# -*- coding: utf-8 -*-
"""
Created on Tue Mar  5 11:08:16 2024

@author: gresshlu
"""

# # box plot
# for group_name, dfs in lq_dfs.items():
#     for df in dfs:
#         n_categories = len(dfs[0]['landscape'].unique())
#         fig_width = 2 + n_categories * 2
#         plt.figure(figsize=(fig_width, 6), dpi=300)
#         sns.boxplot(data=df, x='landscape', y='value', hue='energy', linewidth=2, width=0.75, gap=0.25, whis=[0.01, 0.99], palette='colorblind')
#         if group_name == 'ALQ':
#             plt.title('Stakeholder acceptance of renewable energies in aesthetic landscapes' + lauspree, fontdict={'size': 12, 'weight': 'bold'}, pad=10, wrap=True)
#         elif group_name == 'SELQ':
#             plt.title('Stakeholder acceptance of renewable energies in socio-economic landscapes' + lauspree, fontdict={'size': 12, 'weight': 'bold'}, pad=10, wrap=True)
#         elif group_name == 'ELQ':
#             plt.title('Stakeholder acceptance of renewable energies in ecological landscapes' + lauspree, fontdict={'size': 12, 'weight': 'bold'}, pad=10, wrap=True)
#         plt.xlabel('Landscape', weight='bold')
#         plt.ylabel('Value', weight='bold')
#         counts = dfs[0].groupby(['energy', 'landscape'])['landscape'].value_counts()
#         pv_counts = counts.loc['pv']
#         wind_counts = counts.loc['wind']
#         combined_counts = pd.concat([pv_counts, wind_counts], axis=1, keys=['pv', 'wind'])
#         # Set tick labels outside the loop
#         tick_labels = [f"{landscape}\n(n$_w$={combined_counts.loc[landscape, 'wind']}, n$_p$$_v$={combined_counts.loc[landscape, 'pv']})" for landscape in df['landscape'].unique()]
#         plt.xticks(ticks=range(len(tick_labels)), labels=tick_labels)
#         plt.tick_params(bottom=False, left=False)
#         sns.despine(left=True, bottom=True)
#         plt.legend(frameon=False, loc='upper left', bbox_to_anchor=(1, 0.5), ncols=1)
#         plt.show()



# # plot figure
# fig, ax = plt.subplots(figsize=(10, 12), dpi=400)

# ax = sns.violinplot(data=df_melted, x='value', y='questions', split=True, cut=0, inner='quarts', density_norm='count', color='grey', alpha=0.75)
# # ax = sns.stripplot(data=df_melted, x='value', y='questions')
# # ax = df.plot(kind='density', subplots=True, sharex=True)
# tick_labels = df_melted['questions'].unique()
# ax.set_yticks(ticks=range(len(df_melted['questions'].unique())), labels=tick_labels, fontsize=12, wrap=True)
# ax.tick_params(left=False)

# ax.set_xlabel('')
# ax.set_ylabel('')
# labels = np.arange(0, 120, 20)
# ax.set_xticks(ticks=labels)
# ax.set_xticklabels(labels, size=12)

# ax =  sns.despine(left=True, bottom=True)




# # Initialize the FacetGrid object
# pal = sns.cubehelix_palette(len(df_melted['questions'].unique()), rot=-.5, light=.75)

# g = sns.FacetGrid(df_melted, row='questions', hue='questions', aspect=5, height=1, palette=pal, xlim=(0,100))

# # Draw the densities in a few steps
# g.map(sns.kdeplot, 'value', bw_adjust=.75, clip_on=True, fill=True, alpha=.75, linewidth=2)
# g.map(sns.kdeplot, 'value', clip_on=True, color="w", lw=1.5, bw_adjust=.75)

# # passing color=None to refline() uses the hue mapping
# g.refline(y=0, linewidth=1, linestyle="-", color=None, clip_on=False)

# # Define and use a simple function to label the plot in axes coordinates
# def label(value, color, label):
#     ax = plt.gca()
#     ax.text(0, .2, label, fontweight="bold", color=color,
#             ha="left", va="top", transform=ax.transAxes)
    
# g.map(label, 'value')

# # Set the subplots to overlap
# g.figure.subplots_adjust(hspace=-.75)

# # Remove axes details that don't play well with overlap
# g.set_titles('')
# g.set(yticks=[], ylabel='')
# g.set(xlabel='')
# g.despine(bottom=True, left=True)

# # uncomment the following line if there's a tight layout warning
# # g.fig.tight_layout()

# plt.show()