# -*- coding: utf-8 -*-
"""
Created on Tue Jun 25 15:15:37 2024

@author: gresshlu
"""

import matplotlib.pyplot as plt
from sklearn.impute import KNNImputer
from sklearn.decomposition import PCA
import scipy.cluster.hierarchy as shc
from sklearn.cluster import AgglomerativeClustering
import collections
import seaborn as sns
from matplotlib.lines import Line2D
import matplotlib as mpl
import numpy as np
from textwrap import wrap
import scienceplots

plt.style.use('science')
sns.set_style("whitegrid", {'axes.grid' : True})

from class_data import Data

class Cluster(Data):
    
    fontsizes = {'cluster_title': 20,
                 'cluster_suptitle': 22,
                 'cluster_yticks': 16,
                 'cluster_ylabel': 16,
                 'cluster_legend': 16}
    
    landscapes_cluster_labels_dict = {0: 'recreation',
                  1: 'aesthetic',
                  2: 'agriculture',
                  3: 'forest',
                  4: 'raw materials',
                  5: 'mobility',
                  6: 'cultural history',
                  7: 'settlement areas',
                  8: 'ecological services',
                  9: 'habitats',
                  10: 'water cycle',
                  11: 'recreation',
                  12: 'aesthetic',
                  13: 'agriculture',
                  14: 'forest',
                  15: 'raw materials',
                  16: 'mobility',
                  17: 'cultural history',
                  18: 'settlement areas',
                  19: 'ecological services',
                  20: 'habitats',
                  21: 'water cycle'} # dictionary for coding the question variables to corresponding landscape services

    
    def __init__(self, filepath, region, short, slices=None):
        super().__init__(filepath, region, short, slices=None)
        self.X = None
        self.X_pca = None
        self.cluster_model = None
        self.cluster_labels = None
        self.cluster_df = None
        self.n_cluster = None
        self.cluster_id_dict = {}
        self.qmeans = {}
        self.gmeans = {}
        self.wmeans = {}
        self.pvmeans = {}

    
    def cluster_data(self, slice_name):
        self.load_data()
        self.slice_data(slice_name)
        
        # only use numeric columns in input df
        self.X = self.df_sliced._get_numeric_data()
        
        # filling in missing values using the k-Nearest Neighbors approach
        imputer = KNNImputer(n_neighbors=2, weights='distance')
        self.X = imputer.fit_transform(self.X)
        
        return self.X
    
    def cluster_pca(self, slice_name):
        self.load_data()
        self.slice_data(slice_name)
        self.cluster_data(slice_name)

        # use pca (Principal Component Analysis) to reduce dimensionality to 2 dimension for visualization of results
        # PCA is an unsupervised linear dimensionality reduction and data visualization technique for very high dimensional data
        # tries to preserve the global structure of the data

        pca = PCA(n_components=2, random_state=2)
        self.X_pca = pca.fit_transform(self.X)

        print('Explained Variance Ratio: ' + str(pca.explained_variance_ratio_.cumsum()[1]))
        
        return self.X_pca
    
    def cluster_dendrogram(self, slice_name, linkage):
        self.load_data()
        self.slice_data(slice_name)
        self.cluster_data(slice_name)
        
        # plot dendrogram for best number of clusters
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.dendrogram = shc.dendrogram(shc.linkage(self.X, method=linkage))
        ax.set_title('Cluster dendrogram for ' + self.region, pad=15)
        ax.set_xlabel('')
        ax.set_ylabel('Euclidean distance', labelpad=10)

        # Remove x-axis tick labels
        ax.tick_params(bottom=False, left=True, labelbottom=False)
        ax.spines[['top', 'bottom', 'left', 'right']].set_visible(False)
        plt.show()
        
    def clustering(self, slice_name, linkage):
        self.load_data()
        self.slice_data(slice_name)
        self.cluster_data(slice_name)
        
        # fit model with best number of k from dendrogram
        cluster = AgglomerativeClustering(n_clusters = None, metric ='euclidean', linkage = linkage, 
                                          distance_threshold=600) # adjust threshold based on the dendrogram plot
        self.cluster_model = cluster.fit_predict(self.X)
        self.cluster_labels = cluster.labels_.tolist()
        
        # swap list values for Lusatia-Spreewald so that order of cluster label values from 0 to 1 is correct
        if self.region == 'Lusatia-Spreewald':
            
            self.cluster_labels = [1 if x==0 else 0 for x in self.cluster_labels]
        
        # set cluster labels as second index for df
        self.df_sliced.set_index([self.df_sliced.index, self.cluster_labels], inplace=True)
        self.df_sliced.index.names = ['ID', 'Cluster']
                
        self.df.set_index([self.df.index, self.cluster_labels], inplace=True)
        self.df.index.names = ['ID', 'Cluster']
        
        return self.cluster_model, self.cluster_labels, self.df_sliced, self.df
    
    def get_cluster_ids(self, slice_name, linkage):
        self.load_data()
        self.slice_data(slice_name)
        self.cluster_data(slice_name)
        self.clustering(slice_name, linkage)
        
        self.n_cluster = self.df_sliced.index.unique('Cluster').tolist()
        self.n_cluster = [str(k) for k in self.n_cluster]
        
        for n in self.n_cluster:
        
            cluster_df = self.df_sliced.loc(axis=0)[:, n:n ]
            cluster_id_list = cluster_df.index.get_level_values('ID').tolist()
            cluster_id_list = [str(k) for k in cluster_id_list]
                        
            self.cluster_id_dict[n] = cluster_id_list
                                     
        return self.n_cluster, self.cluster_id_dict
    
    def cluster_means(self, slice_name, linkage):
        self.load_data()
        self.slice_data(slice_name)
        self.cluster_data(slice_name)
        self.clustering(slice_name, linkage)
        
        n_cluster = self.df_sliced.index.unique('Cluster').tolist()
                 
        for n in n_cluster:
            
            cluster_df = self.df_sliced.loc(axis=0)[:, n:n]
            cluster_num = cluster_df._get_numeric_data()
            
            question_means = cluster_num.mean(axis=0)
            
            self.qmeans[n] = question_means
                        
            grand_mean = question_means.mean()
            
            self.gmeans[n] = grand_mean
            
            cluster_wind = cluster_num.loc[:, cluster_num.columns.str.startswith('W')]
            wind_mean = cluster_wind.mean(axis=0)
            wind_grand_mean = wind_mean.mean()
            
            self.wmeans[n] = wind_grand_mean
            
            cluster_pv = cluster_num.loc[:, cluster_num.columns.str.startswith('PV')]
            pv_mean = cluster_pv.mean(axis=0)
            pv_grand_mean = pv_mean.mean()
            
            self.pvmeans[n] = pv_grand_mean    
    
    def cluster_describe(self, slice_name, linkage):
        self.load_data()
        self.slice_data(slice_name)
        self.cluster_data(slice_name)
        self.clustering(slice_name, linkage)
        self.cluster_means(slice_name, linkage)
        
        # print number of clusters
        print(f'Number of Clusters for {self.region} = {1+np.amax(self.cluster_labels)}')
        print()
        
        # print counter for each cluster
        print(f'AgglomerativeClustering w/ {linkage} result for {self.region}: ')
        print(collections.Counter(self.cluster_model))
        print()
        print('----------------------------------------------------')
        
        n_cluster = self.df_sliced.index.unique('Cluster').tolist()
         
        for n in n_cluster:
            
            cluster_df = self.df_sliced.loc(axis=0)[:, n:n]
            cluster_num = cluster_df._get_numeric_data()
            
            print(f'CLUSTER {n}')
            print()
            
            print(f'Descriptive statistics for Cluster {n} in {self.region}:\n')
            print(cluster_num.describe())
            print()
                     
            print(f'Question means for Cluster {n} in {self.region}:\n')
            print(self.qmeans[n])
            print()
            
            print(f'Grand mean for Cluster {n} in {self.region}:\n')
            print(self.gmeans[n])
            print()
            
            print(f'Wind grand mean for Cluster {n} in {self.region}:\n')
            print(self.wmeans[n])
            print()
            
            print(f'PV grand mean for Cluster {n} in {self.region}:\n')
            print(self.pvmeans[n])
            print()
            print('----------------------------------------------------')
            
    def cluster_count_by_category(self, slice_name, linkage, category):
            self.load_data()
            self.slice_data(slice_name)
            self.cluster_data(slice_name)
            self.clustering(slice_name, linkage)
            
            n_cluster = self.df_sliced.index.unique('Cluster').tolist()
                       
            for n in n_cluster:
                
                cluster_df = self.df_sliced.loc(axis=0)[:, n:n]
            
                cluster_value_count = cluster_df[category].value_counts()
            
                total_count = self.df_sliced[category].value_counts()
                
                print(f'CLUSTER {n}')
                print()
            
                print(f'Counts by category for Cluster {n} in {self.region}:\n')
                print(cluster_value_count)
                print()
            
                share = cluster_value_count.divide(total_count)
                print(f'Share of counts by category for Cluster {n} in {self.region}:\n')
                print(share)
                print()
                print('----------------------------------------------------')           
        
    def cluster_plot(self, slice_name, linkage, save=None):
        self.load_data()
        self.slice_data(slice_name)
        self.cluster_data(slice_name)
        self.clustering(slice_name, linkage)
        self.cluster_means(slice_name, linkage)
        
        n_cluster = self.df_sliced.index.unique('Cluster').tolist()

        index_count = self.df_sliced.groupby(level=1).size()
        
        print(index_count)
              
        fig, ax = plt.subplots(nrows=1, ncols=len(n_cluster), figsize=((len(n_cluster)*8),6), sharey=True)
        
        index_list = self.qmeans[0].index.tolist()
        wind_list = [k for k in index_list if 'W' in k]
        palette = [self.color_wind if x in wind_list else self.color_pv for x in self.qmeans[0].index]
                        
        for n in n_cluster:
            
            sns.barplot(data=self.qmeans[n], width=.7, ax=ax[n], palette=palette, edgecolor='k')
            
            # add grid
            ax[n].grid(True, axis='y')

            # remove frame
            ax[n].spines["top"].set_visible(False)
            ax[n].spines["right"].set_visible(False)
            ax[n].spines["left"].set_visible(False)
            ax[n].spines["bottom"].set_visible(False)

            # Make x tick labels vertical
            plt.sca(ax[n])
            plt.xticks(rotation=45, ha='right', va='top')
            
            # ste y-tick range and labels
            ax[n].set_yticks(range(0, 120, 20))
            ax[n].set_yticklabels(range(0, 120, 20), size=self.fontsizes['cluster_yticks'])
            ax[n].set_ylim(0, 100)
            ax[0].set_ylabel('\n'.join(wrap('mean suitability score of landscape service for renewable energies', 40)), size=self.fontsizes['cluster_ylabel'], labelpad=15)

            # Add title for both plots
            n_counts = index_count[n]
            ax[n].set_title(f'Cluster {n+1} (N={n_counts})', y=1.05, size=self.fontsizes['cluster_title'], pad=20)
            
            # Increase the spacing between the bars
            ax[n].bar(range(1, 22), height=[0] * 21, width=0.5, color='black', edgecolor='black', linewidth=1)

            # Add the horizontal red line and text annotation
            gmean_line = ax[n].axhline(y=self.gmeans[n], xmin=0.0455, xmax=0.953, color='k', linestyle='-', lw=3)

            # Add the blue horizontal line for wind mean
            ax[n].hlines(y=self.wmeans[n], xmin=-0.5, xmax=10.5, colors='#E8441A', linestyles='--', lw=3)
            
            # Add the orange horizontal line for pv mean
            ax[n].hlines(y=self.pvmeans[n], xmin=10.5, xmax=21.5, colors='#E8441A', linestyles=':', lw=3)
            
        # Set the x tick labels
        for ax_, x_dict in zip(fig.axes, [(getattr(self, slice_name + '_cluster_labels_dict')), (getattr(self, slice_name + '_cluster_labels_dict')), (getattr(self, slice_name + '_cluster_labels_dict'))]):
            ax_.set_xticks(range(0, (len(self.qmeans[0]))))
            ax_.set_xticklabels([x_dict[tick] if tick in x_dict else "" for tick in ax_.get_xticks()], size=14)


        # Create custom legend handles and labels
        blue_line_obj = Line2D([], [], color='#E8441A', linestyle='--', lw=3, label='Wind Mean')
        yellow_line_obj = Line2D([], [], color='#E8441A', linestyle=':', lw=3, label='PV Mean')
        wind_bar_obj = mpl.patches.Patch(color=self.color_wind, lw=1, fill=True, label='Wind')
        pv_bar_obj = mpl.patches.Patch(color=self.color_pv, lw=1, fill=True, label='Wind')

        # Add the custom handles and labels to the legend
        handles, labels = ax[0].get_legend_handles_labels()
        handles += [wind_bar_obj, pv_bar_obj, gmean_line, blue_line_obj, yellow_line_obj]
        labels += ['Wind', 'PV', 'Overall mean', 'Wind mean', 'PV mean']

        fig.legend(handles=handles, labels=labels, loc='right', bbox_to_anchor=(1.125, 0.5), fontsize=self.fontsizes['cluster_legend'])
        
        # Add title for the whole plot
        fig.suptitle(f'Clusters of stakeholder perspectives (n={self.n}) on the suitability of landscapes for renewable energies in the {self.region} region',
                     ha='center', size=self.fontsizes['cluster_suptitle'])

        plt.tight_layout()

        # set save argument
        if save:
            plt.savefig(f'plots/cluster_{self.short}.jpg', bbox_inches='tight', dpi=self.dpi)

        plt.show()
        
lauspree = Cluster('data_source/lauspree_complete.csv', 'Lusatia-Spreewald', 'lauspree')
ingo = Cluster('data_source/ingo_complete.csv', 'Ingolstadt', 'ingo')

# lauspree.get_cluster_ids('landscapes', 'ward')
# ingo.cluster_plot('landscapes', 'ward')
# lauspree.cluster_plot('landscapes', 'ward')


# lauspree.cluster_means('landscapes', 'ward')
