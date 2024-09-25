# -*- coding: utf-8 -*-
"""
Created on Tue Apr  2 11:18:40 2024

@author: gresshlu
"""

import pandas as pd
import numpy as np


class Data():
    """class for the questions of the survey"""
    
    # define class variables (callable with self.variablename)
    attributes_dict = {'ID': 'ID',
                       'attribute_1': 'stakeholder',
                       'attribute_2': 'category', 
                       'attribute_3': 'field',
                       'attribute_4': 'region',
                       'attribute_12': 'place'
                       } # dictionary for last 5 columns in every data csv file (stakeholder attributes)
    
    energy_transition_dict = {'EE1_SQ001': 'What is your personal attitude towards the energy transition in Germany?',
                              'EE1_SQ002': 'What is your personal attitude towards the energy transition in the region?',
                              'EE1_SQ003': 'To what extent have you been involved with the energy transition in the region?',
                              'EE1_SQ004': 'How do you think the energy transition will affect the landscape in your immediate neighbourhood?',
                              'EE1_SQ005': 'How would you assess a change in the landscape in your immediate neighbourhood as a result of the energy transition?'
                              }
    
    energy_sources_dict = {'EE2_SQ001': 'gas',
                           'EE2_SQ002': 'coal',
                           'EE2_SQ003': 'oil',
                           'EE2_SQ004': 'nuclear power',
                           'EE2_SQ005': 'wind energy',
                           'EE2_SQ006': 'solar energy',
                           'EE2_SQ007': 'biomass',
                           'EE2_SQ008': 'hydropower',
                           'EE2_SQ009': 'geothermal energy',
                           'EE2_SQ010': 'no answer'
                           }
    
    energy_transition_statements_dict = {'EE3_SQ001': 'Implementing the energy transition in Germany is a necessity.',
                                         'EE3_SQ002': 'Implementing the energy transition in the region is a necessity.',
                                         'EE3_SQ003': "I think that the energy transition can be implemented in Germany in line with the government's targets.",
                                         'EE3_SQ004': "I think that the energy transition can be implemented in the region in line with the government's targets.",
                                         'EE3_SQ005': 'I am willing to accept changes to the landscape in my immediate neighbourhood so that the energy transition can be achieved.'
                                         }
    
    expansion_dict = {'EE4_SQ001': 'pace of expansion of renewable energies in the region',
                      'EE4_SQ002': 'public participation opportunities in the planning of renewable energies in the region',
                      'EE4_SQ003': 'current allocation and use of space for renewable energies in the region'
                      }
    
    law_dict = {'EE6_SQ001': 'How should the legal framework for the planning of renewable energies be organised?'}
    
    siting_dict = {'EE7_SQ001': 'At what level should the siting of renewable energies be decided?',
                   'EE7_SQ002': 'Who should be the executing agencies for renewable energy projects?'
                   }
    
    siting_statements_dict = {'EE8_SQ001': 'I think it is right how the siting of renewable energies is currently being organised.',
                              'EE8_SQ002': 'I have sufficient access to information on the siting process of renewable energies.',
                              'EE8_SQ003': 'The process of choosing a site for renewable energies is transparent and comprehensible for me.'
                              }
    
    landscapes_dict = {'W3_SQ001': 'provision of space for recreation,\ntourism, and leisure',
                  'W3_SQ002': 'place of aesthetic\nlandscape perception',
                  'W4_SQ001': 'agricultural land use',
                  'W4_SQ002': 'forestal land use',
                  'W4_SQ003': 'extraction of\n(mineral) raw materials',
                  'W4_SQ004': 'provision of mobility\nand infrastructure',
                  'W4_SQ005': 'archive of the cultural history\nand architectural heritage',
                  'W5_SQ001': 'provision of\nsettlement areas',
                  'W8_SQ001': 'ecological services',
                  'W8_SQ002': 'provision of habitats\nfor animal and plant species',
                  'W8_SQ003': 'regulation of\nthe water cycle',
                  'PV3_SQ001': 'provision of space for recreation,\ntourism, and leisure',
                  'PV3_SQ002': 'place of aesthetic\nlandscape perception',
                  'PV4_SQ001': 'agricultural land use',
                  'PV4_SQ002': 'forestal land use',
                  'PV4_SQ003': 'extraction of\n(mineral) raw materials',
                  'PV4_SQ004': 'provision of mobility\nand infrastructure',
                  'PV4_SQ005': 'archive of the cultural history\nand architectural heritage',
                  'PV5_SQ001': 'provision of\nsettlement areas',
                  'PV8_SQ001': 'ecological services',
                  'PV8_SQ002': 'provision of habitats\nfor animal and plant species',
                  'PV8_SQ003': 'regulation of\nthe water cycle'
                  }
    
    gis_dict = {'provision of space for recreation,\ntourism, and leisure': 'RTL',
                'place of aesthetic\nlandscape perception': 'LAS',
                'agricultural land use': 'AGR',
                'forestal land use': 'WOOD',
                'extraction of\n(mineral) raw materials': 'RAW',
                'provision of mobility\nand infrastructure': 'TIF',
                'archive of the cultural history\nand architectural heritage': 'HIS',
                'provision of\nsettlement areas': 'RES',
                'ecological services': 'ECO',
                'provision of habitats\nfor animal and plant species': 'PRO',
                'regulation of\nthe water cycle': 'WAT',
                'provision of space for recreation,\ntourism, and leisure': 'RTL',
                'place of aesthetic\nlandscape perception': 'LAS',
                'agricultural land use': 'AGR',
                'forestal land use': 'WOOD',
                'extraction of\n(mineral) raw materials': 'RAW',
                'provision of mobility\nand infrastructure': 'TIF',
                'archive of the cultural history\nand architectural heritage': 'HIS',
                'provision of\nsettlement areas': 'RES',
                'ecological services': 'ECO',
                'provision of habitats\nfor animal and plant species': 'PRO',
                'regulation of\nthe water cycle': 'WAT'
                }
      
    renewables_dict = {'W1_SQ001': 'How important is the increased expansion of renewable energy facilities in the region?',
                       'W1_SQ002': 'To what extent have you been involved with the expansion of renewable energy facilities in the region?',
                       'W1_SQ003': 'How do you rate the aesthetics of an renewable energy facility?',
                       'W1_SQ004': 'How do you rate the aesthetics of landscapes in which renewable energy facilities are installed?',
                       'PV1_SQ001': 'How important is the increased expansion of renewable energy facilities in the region?',
                       'PV1_SQ002': 'To what extent have you been involved with the expansion of renewable energy facilities in the region?',
                       'PV1_SQ003': 'How do you rate the aesthetics of an renewable energy facility?',
                       'PV1_SQ004': 'How do you rate the aesthetics of landscapes in which renewable energy facilities are installed?'
                       }
    
    renewables_expansion_dict = {'W2_SQ001': 'pace of expansion of wind/solar in the region',
                                 'W2_SQ002': 'public participation opportunities in the planning of wind/solar in the region',
                                 'W2_SQ003': 'current allocation and use of space for wind/solar in the region',
                                 'PV2_SQ001': 'pace of expansion of wind/solar in the region',
                                 'PV2_SQ002': 'public participation opportunities in the planning of wind/solar in the region',
                                 'PV2_SQ003': 'current allocation and use of space for wind/solar in the region'
                                 }
    
    field_dict = {'Bürgerinitiative': 'bi',
                  'Wirtschaftsverband': 'wivb',
                  'Bürgermeister': 'bm',
                  'Wasserwirtschaft': 'wawi',
                  'Natur- und Artenschutz': 'nasch',
                  'Landwirtschaft': 'lawi',
                  'Sportverein': 'sport',
                  'Landschaftspflege': 'lapf',
                  'Regionalmanagement': 'regiom',
                  'Umwelt- und Klimaschutz': 'uksch',
                  'Windenergie': 'wind',
                  'Projektentwicklung': 'projent',
                  'Fraktionssprecher Energie': 'frak_energie',
                  'Denkmalschutz': 'denksch',
                  'Tourismus': 'tourism',
                  'Agrargenossenschaft': 'agrargen',
                  'Forstwirtschaft': 'fowi',
                  'Wirtschaftsförderung': 'wifö',
                  'Energieversorgung': 'enver',
                  'Regionalsprecher': 'regsprech',
                  'Bauleitplanung': 'baulp',
                  'Energiegenossenschaft': 'energen',
                  'Energiewirtschaft': 'enerwi',
                  'Solarenergie': 'solar'
                  }
    
    category_dict = {'Zivilgesellschaft': 'zg',
                        'Interessenvertretung': 'iv',
                        'Kommunalpolitik': 'kp',
                        'Kommunalverwaltung': 'kv',
                        'Landesverwaltung': 'lv',
                        'Landespolitik': 'lp',
                        'Regionalpolitik': 'rp',
                        'Wirtschaft': 'wi'
                        }

    
    slices = {'energy_transition': np.r_[0:5, -5:0],
              'energy_sources': np.r_[5:14, -5:0],
              'energy_transition_statements': np.r_[15:20, -5:0],
              'expansion': np.r_[20:23, -5:0],
              'law': np.r_[24:25, -5:0],
              'siting': np.r_[25:27, -5:0],
              'siting_statements': np.r_[27:30, -5:0],
              'landscapes': np.r_[37:45, 47:50, 57:65, 67:70, -5:0],
              'renewables': np.r_[30:34, 50:54, -5:0],
              'renewables_expansion': np.r_[34:37, 54:57, -5:0],
              'complete': np.r_[0:79]}
    
    color_wind = '#1B58E9'
    color_pv = '#E9AC1A'
            
    # initialize class with object variables
    def __init__(self, filepath, region, short, slices=None):
            self.filepath = filepath
            self.region = region
            self.short = short
            self.slices = slices or self.slices
            self.df = None
            self.df_sliced = None
            self.df_melted = None
            self.n = None
            self.df_subset = None
            self.subset_id_dict = {}
            self.n_subset = {}
            self.energy_list = None
            
    def load_data(self):
        try:
            self.df = pd.read_csv(filepath_or_buffer=self.filepath, sep=',', header=0, index_col=0)
            # rename column headers for attribute columns
            self.df.rename(columns=self.attributes_dict, inplace=True)
            # name index with 'ID'
            self.df.index.name = 'ID'
            self.n = len(self.df)
            return self.df, self.n
        except FileNotFoundError:
            print(f"Error: File '{self.filename}' not found.")
            return None
        
    def slice_data(self, slice_name):
        self.load_data()
        
        # slice the df according to the predefined slices for the questions' data
        self.df_sliced = self.df.iloc[:, self.slices[slice_name].tolist()].copy()
        
        return self.df_sliced
    
    def melt_data(self, slice_name):
        self.load_data()
        self.slice_data(slice_name)
        
        # melt the question columns to store all question_ids and values in one column each
        self.df_melted = pd.melt(self.df_sliced.reset_index(), id_vars=[*self.attributes_dict.values()],
                        var_name=slice_name, value_name='values')
        
        # create new column containing info about the energy technology
        self.df_melted['energy'] = np.where(self.df_melted[slice_name].str.contains('W'), 'Wind', np.where(self.df_melted[slice_name].str.contains('PV'), 'PV', ''))

        self.df_melted[slice_name] = self.df_melted[slice_name].map(getattr(self, slice_name + '_dict'))
        
        self.energy_list = self.df_melted['energy'].unique().tolist()
               
        return self.df_melted
    
    def melt_drop_na(self, slice_name):
        self.load_data()
        self.slice_data(slice_name)
        self.melt_data(slice_name)
        
        self.df_melted.dropna(subset=['values'], inplace=True)
        
        return self.df_melted
    
    def subset_id(self, column):
        self.load_data()
        
        if column == 'field':
            self.df[column] = self.df[column].replace(self.field_dict)
        else:
            self.df[column] = self.df[column].replace(self.category_dict)
            
        subset_list = self.df[column].unique().tolist()
                
        for subset in subset_list:
            
            df = self.df[self.df[column] == subset]
            subset_id_list = df.index.get_level_values('ID').unique().tolist()
            subset_id_list = [str(k) for k in subset_id_list]
            
            self.n_subset[subset] = len(subset_id_list)
            
            self.subset_id_dict[subset] = subset_id_list
                    
        return self.n_subset, self.subset_id_dict
        
    def subset(self, column, subset, slice_name):
        
        self.df_subset = self.df_melted[self.df_melted[column] == subset]
        
        self.subset_id_list = self.df_subset['ID'].unique().tolist()
        self.subset_id_list = [str(k) for k in self.subset_id_list]

        return self.df_subset, self.subset_id_list

        
lauspree = Data('data_source/lauspree_complete.csv', 'Lusatia-Spreewald', 'lauspree')
ingo = Data('data_source/ingo_complete.csv', 'Ingolstadt', 'ingo')

lauspree.melt_data('landscapes')