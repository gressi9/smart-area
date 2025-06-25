# -*- coding: utf-8 -*-
"""
Created on Thu Jan 23 14:48:52 2025

@author: gresshlu
"""

from collections import Counter, defaultdict
import glob
import locale
import re
import string
import time
import textwrap
import itertools
from typing import Dict, List, Literal, Optional, Set, Tuple, Union

import matplotlib as mpl
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
from matplotlib_scalebar.scalebar import ScaleBar
from matplotlib import ticker
from matplotlib import rcParams
import matplotlib.image as img
import matplotlib.patheffects as path_effects
import matplotlib.lines as mlines
import matplotlib.colors as mcolors
import pandas as pd
import numpy as np
import geopandas as gpd
import seaborn as sns
import scipy.cluster.hierarchy as shc
import rasterio as rio

from scipy.stats import mannwhitneyu, wilcoxon, friedmanchisquare, shapiro
from plottable import Table, ColDef
from sklearn.cluster import AgglomerativeClustering
from sklearn.decomposition import PCA
from sklearn.impute import KNNImputer
from textwrap import wrap
from rasterio.plot import plotting_extent
from rasterio.mask import mask
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from shapely.geometry import mapping
from statannotations.Annotator import Annotator
from statsmodels.stats.multitest import multipletests
from scipy.stats import pearsonr, spearmanr, kendalltau

from helper import Helper

sns.set_style("whitegrid", {"axes.grid": True})


class CodeComplete(Helper):

    def __init__(
        self,
        filepaths: Dict[str, str],
        region: str,
        short: str,
        crs: str,
        crs_name: str,
        outpaths: Dict[str, str],
        slices: Optional[Dict[str, np.ndarray]] = None,
    ):
        super().__init__()
        self.filepaths = filepaths  # Filepaths for the region
        self.region = region  # Full name of the region
        self.short = short  # Short name for the region
        self.crs = crs  # Coordinate Reference System
        self.crs_name = crs_name  # Name of the Coordinate Reference System
        self.outpaths = outpaths  # Output filepaths for the region
        self.slices = slices or self.slices  # Slices for the region

        # Load the data once in the constructor
        self.lq_df = self.read_xlsx()
        self.fill_columns()  # fills empty rows with the previous row's values

        self.df_survey = self.read_csv()

        # Initialize valid inputs for survey data
        self.valid_categories = self.df_survey["category"].unique()
        self.valid_fields = self.df_survey["field"].unique()
        self.valid_ids = self.df_survey.index.get_level_values(0).unique().tolist()
        self.valid_clusters = np.unique(self.clustering()).tolist()

        # Initialize lists for valid inputs of landscape data
        self.valid_ls = self.lq_df["LS_TEXT"].unique()
        self.valid_lq = self.lq_df["LQ_TEXT"].unique()
        self.valid_ac = self.lq_df["AREA_CODE"].unique()

        self.valid_ls_survey = [
            x for x in self.valid_ls if x not in ["MIL", "TEX"]
        ]  # list where 'MIL' and 'TEX' are removed for the survey data

        self.valid_columns: List[str] = [
            k for k in self.attributes_dict.values() if "ID" not in k
        ]

        # Initialize dicts once
        self.cc_dict = self.get_color_codes()
        self.lq_names_dict = self.create_lq_names_dict()
        self.ls_names_dict = self.create_ls_names_dict()
        self.ac_names_dict = self.create_ac_names_dict()

        # Initialize shape files list once
        self.shapes_list: List[str] = glob.glob(
            self.filepaths["shapes"]
        )  # change directory if necessary

        # Create the LQ dictionary once
        self.lq_dict = self.create_lq_dict()

        self.area_codes_restriction = self.get_area_codes_restriction()
        self.key_list_restrictions = [
            *self.area_codes_restriction[self.energy[0]].keys()
        ]

        self.valid_levels = ["base", "dissolved", "overlay", "full"]
        self.valid_restrictions_plot = ["exc", "res", "free", "merged"]

    ###CLASS VARIABLES###

    dpi: int = 1200
    energy: List[str] = ["wind", "pv"]
    color_wind: str = "#1B58E9"  # blue color for wind
    color_pv: str = "#E9AC1A"  # orange color for pv

    cmap_raster: str = "RdYlGn"  # colormap for raster plots
    fp_north_arrow: str = "X:/SmartArea/python/gis_source/north_arrow.png"
    fp_shape_ger: str = "X:/SmartArea/python/gis_source/ger.shp"

    cmap_shape = {
        "exc": "#C00505",
        "res": "#FDC000",
        "free": "#09B054",
    }

    @property
    def samplesize(self) -> int:
        """Returns the number of rows in the survey DataFrame."""
        return len(self.df_survey) if self.df_survey is not None else 0

    ##FONTSIZES###

    fontsizes_cluster: Dict[str, int] = {
        "title": 10,
        "suptitle": 11,
        "yticks": 9,
        "ylabel": 9,
        "legend": 9,
    }

    fontsizes_map: Dict[str, int] = {
        "title": 20,
        "suptitle": 22,
        "legend": 16,
        "colorbar_ticks": 16,
        "colorbar_label": 16,
        "scalebar": 16,
        "crs_annotate": 9,
        "city_labels": 16,
    }

    category_colors = {
        11: "#ad1007",  # red
        12: "#ec7741",  # orange
        13: "#f7ce5d",  # yellow-orange
        21: "#0b3b79",  # dark blue
        22: "#349adf",  # medium blue
        23: "#94e1f8",  # very light blue
        31: "#048039",  # dark green
        32: "#5fdd5b",  # medium green
        33: "#caf0a0",  # lime green
    }

    ###TRANSLATE###

    translations: Dict[str, Dict[str, Dict[str, str]]] = {
        "en": {
            "figure": {"fig_title": "Figure"},
            "cluster_plot": {
                "ylabel": "mean suitability of landscape service",
                "xlabel": "landscape service",
                "ax_title": "Cluster {cluster_name} (n = {n_counts})",
                "legend_1": "Group mean",
                "legend_2": "Wind mean",
                "legend_3": "PV mean",
                "suptitle": "{region} region",
            },
            "boxplot": {
                "mean": "Mean",
                "median": "Median",
                "ylabel": "suitability of landscape service",
                "high": "high",
                "low": "low",
                "ALQ": "Aesthetic landscape\nqualities",
                "SELQ": "Socio-economic landscape qualities",
                "ELQ": "Ecological landscape qualities",
                "Cluster 0": "Restrictive Cluster",
                "Cluster 1": "Supportive Cluster",
            },
            "map_general": {
                "county": "County boundaries",
                "texc": "Technical exclusion",
                "wind zones": "Designated wind areas",
                "wea": "Wind turbines",
                "colorbar": "mean suitability of landscape",
                "colorbar_agreement": "Degree of agreement",
                "landscape": "Landscape",
                "category": "Category",
                "field": "Field",
            },
            "legend_restriction": {
                "exc": "Exclusion areas",
                "res": "Restricted areas",
                "free": "Areas free of restriction",
            },
            "legend_restriction_single": {
                "exc": "Exclusion areas",
                "res": "Restricted areas",
                "free": "Areas free of restriction",
            },
            "map_all": {
                "title": "Stakeholder perspectives (N = {samplesize}) on the suitability\nof landscapes for {energy_name}\nin the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})"
            },
            "map_landscapes_survey": {
                "title": "Stakeholder perspectives (N = {samplesize})\non the suitability of landscape '{landscape_name}' for {energy_name}\nin the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})"
            },
            "map_id": {
                "title": "Stakeholder perspective (ID {id_nr})\non the suitability of landscapes for {energy_name}\nin the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})"
            },
            "map_field": {
                "title": "Perspective of '{field_name}' (n = {n_field})\non the suitability of landscapes for {energy_name}\nin the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})"
            },
            "map_category": {
                "title": "Perspective of {category_name} (n = {n_category})\non the suitability of landscapes for {energy_name}\nin the {region} region \n(min = {minval:0.2f}, max = {maxval:0.2f})"
            },
            "map_cluster": {
                "title": "Perspective of cluster {cluster_name} (n = {n_cluster})\non the suitability of landscapes for {energy_name}\n in the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})"
            },
            "map_agreement_merged": {
                "title": "Degree of agreement between stakeholder perspectives (N = {samplesize})\nand the planning law for {energy_name}\nin the {region} region",
                "tick_labels": ["Excluded", "Restricted", "Free"],
            },
            "map_agreement_exc": {
                "title": "Degree of agreement between stakeholder perspectives (N = {samplesize})\nand the planning law category of excluded areas\nfor {energy_name} in the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})",
                "tick_labels": ["High", "Medium", "Low"],
            },
            "map_agreement_res": {
                "title": "Degree of agreement between stakeholder perspectives (N = {samplesize})\nand the planning law category of restricted areas\nfor {energy_name} in the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})",
                "tick_labels": ["Low", "High", "Low"],
            },
            "map_agreement_free": {
                "title": "Degree of agreement between stakeholder perspectives (N = {samplesize})\nand the planning law category of potentially restriction-free areas\nfor {energy_name} in the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})",
                "tick_labels": ["Low", "Medium", "High"],
            },
            "map_match": {
                "title": "Comparison of stakeholder perspectives (N = {samplesize})\nwith the planning law for {energy_name}\nin the {region} region",
                "tick_labels": ["No match", "Match"],
            },
            "map_comparison": {
                "title": "Categorical comparison of planning law and\nstakeholder perspectives (N = {samplesize})\n for {energy_name} in the {region} region",
                "colorbar_label": "Compared categories",
            },
            "map_restriction_exc": {
                "title": "Exclusion areas for {energy_name} in the {region} region ({level})",
            },
            "map_restriction_res": {
                "title": "Restricted areas for {energy_name} in the {region} region ({level})",
            },
            "map_restriction_free": {
                "title": "Potentially free areas for {energy_name} in the {region} region ({level})",
            },
            "map_restriction_full": {
                "title": "Spatial planning corridor for\n{energy_name} in the {region} region"
            },
            "annotation_categories": {
                "text": """Category coding legend:
                
                First digit: planning law
                Second digit: stakeholder perspective

                1 = Exclusion area
                2 = Restricted area
                3 = free of restriction"""
            },
        },
        "de": {
            "figure": {"fig_title": "Abbildung"},
            "cluster_plot": {
                "ylabel": """mittlerer Eignungswert 
                der Landschaftsleistung""",
                "xlabel": "Landschaftsleistung",
                "ax_title": "Cluster {cluster_name} (n = {n_counts})",
                "legend_1": "Mittelwert",
                "legend_2": "Mittelwert Wind",
                "legend_3": "Mittelwert PV",
                "suptitle": """Cluster der Akteursperspektiven (n = {samplesize}) zur Eignung 
                von Landschaften für erneuerbare Energien in der Region {region}""",
            },
            "boxplot": {
                "mean": "Mittelwert",
                "median": "Median",
                "ylabel": "Eignungswert der Landschaftsleistung",
                "high": "hoch",
                "low": "niedrig",
                "ALQ": "Ästhetische\nLandschaftsqualitäten",
                "SELQ": "Sozio-ökonomische Landschaftsqualitäten",
                "ELQ": "Ökologische Landschaftsqualitäten",
                "Cluster 0": "Restriktiver Cluster",
                "Cluster 1": "Befürwortender Cluster",
            },
            "map_general": {
                "county": "Landkreisgrenzen",
                "texc": "Technischer Ausschluss",
                "wind zones": "Windenergieeignungsgebiete",
                "wea": "Windenergieanlagen",
                "colorbar": "mittlerer Eignungswert der Landschaft",
                "colorbar_agreement": "Grad der Übereinstimmung",
                "landscape": "Landschaft",
                "category": "Kategorie",
                "field": "Feld",
            },
            "legend_restriction": {
                "exc": "Ausschlussgebiete",
                "res": "Restriktionsgebiete",
                "free": "Potenziell freie Gebiete",
            },
            "legend_restriction_single": {
                "exc": "Ausschlussgebiete",
                "res": "Restriktionsgebiete",
                "free": "Potenziell freie Gebiete",
            },
            "map_all": {
                "title": "Akteursperspektiven (N = {samplesize})\nzur Eignung von Landschaften für {energy_name}\n in der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})"
            },
            "map_landscapes_survey": {
                "title": "Akteursperspektiven (N = {samplesize}) zur Eignung von Landschaft '{landscape_name}' für {energy_name} in der Region {region}"
                "" + "\n(min = {minval:0.2f}, max = {maxval:0.2f})"
            },
            "map_id": {
                "title": "Akteursperspektive (ID {id_nr})\nzur Eignung von Landschaften für {energy_name}\nin der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})"
            },
            "map_field": {
                "title": "Perspektive der Gruppe '{field_name}' (n = {n_field})\nzur Eignung von Landschaften für {energy_name}\nin der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})"
            },
            "map_category": {
                "title": "Perspektive der Gruppe '{category_name}' (n = {n_category})\nzur Eignung von Landschaften für {energy_name} in der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})"
            },
            "map_cluster": {
                "title": "Perspektive des Cluster {cluster_name} (n = {n_cluster})\nzur Eignung von Landschaften für {energy_name}\nin der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})"
            },
            "map_agreement_merged": {
                "title": "Grad der Übereinstimmung zwischen den Akteursperspektiven (N = {samplesize})\nund dem Planungsrecht für {energy_name}\nin der Region {region}",
                "tick_labels": ["Ausschluss", "Restriktion", "Frei"],
            },
            "map_agreement_exc": {
                "title": "Grad der Übereinstimmung zwischen den Akteursperspektiven (N = {samplesize})\nund der planungsrechtlichen Kategorie der Ausschlussgebiete\n für {energy_name} in der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})",
                "tick_labels": ["Hoch", "Mittel", "Niedrig"],
            },
            "map_agreement_res": {
                "title": "Grad der Übereinstimmung zwischen den Akteursperspektiven (N = {samplesize})\nund der planungsrechtlichen Kategorie der Restriktionsgebiete\nfür {energy_name} in der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})",
                "tick_labels": ["Niedrig", "Hoch", "Niedrig"],
            },
            "map_agreement_free": {
                "title": "Grad der Übereinstimmung der Akteursperspektiven (N = {samplesize})\nund der planungsrechtlichen Kategorie der\npotenziell restriktionsfreien Gebiete für {energy_name}\nin der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})",
                "tick_labels": ["Niedrig", "Mittel", "Hoch"],
            },
            "map_match": {
                "title": "Vergleich der Akteursperspektiven (N = {samplesize})\nmit dem Planungsrecht für {energy_name}\nin der Region {region}",
                "tick_labels": ["keine Übereinstimmung", "Übereinstimmung"],
            },
            "map_comparison": {
                "title": "Kategorieller Vergleich der Akteursperspektiven (N = {samplesize})\nmit dem Planungsrecht für {energy_name}\n in der Region {region}",
                "colorbar_label": "Verglichene Kategorien",
            },
            "map_restriction_exc": {
                "title": "Ausschlussgebiete für {energy_name} in der Region {region} ({level})",
            },
            "map_restriction_res": {
                "title": "Restriktionsgebiete für {energy_name} in der Region {region} ({level})",
            },
            "map_restriction_free": {
                "title": "Potenziell freie Gebiete für {energy_name} in der Region {region} ({level})",
            },
            "map_restriction_full": {
                "title": "Räumlicher Handlungskorridor für {energy_name} in der Region {region}"
            },
            "annotation_categories": {
                "text": """Kategoriekodierung:

                Zweistellige Zahlenkombination:
                1 = Ausschlussgebiet
                2 = Restriktionsgebiet
                3 = Restriktionsfrei
                
                Erste Ziffer = Planungsrecht
                Zweite Ziffer = Akteursperspektive
                """
            },
        },
    }

    translations_columns: Dict[str, Dict[str, Dict[str, str]]] = {
        "en": {
            "category": {
                "Zivilgesellschaft": "Civil society",
                "Interessenvertretung": "Interest groups",
                "Kommunalpolitik": "Local politics",
                "Kommunalverwaltung": "Municipal administration",
                "Landesverwaltung": "State administration",
                "Landespolitik": "State politics",
                "Regionalpolitik": "Regional politics",
                "Wirtschaft": "Economy",
            },
            "field": {
                "Bürgerinitiative": "Citizens' initiative",
                "Wirtschaftsverband": "Industry body",
                "Bürgermeister": "Mayors",
                "Wasserwirtschaft": "Water management",
                "Natur- und Artenschutz": "Nature and species conservation",
                "Landwirtschaft": "Agriculture",
                "Sportverein": "Sports club",
                "Landschaftspflege": "Landscape conservation",
                "Regionalmanagement": "Regionalmanagement",
                "Umwelt- und Klimaschutz": "Environmental and climate protection",
                "Windenergie": "Wind energy associations",
                "Projektentwicklung": "Project development",
                "Fraktionssprecher Energie": "Spokesman for energy of a parliamentary group",
                "Denkmalschutz": "Monument protection",
                "Tourismus": "Tourism",
                "Agrargenossenschaft": "Agricultural co-operatives",
                "Forstwirtschaft": "Forestry",
                "Wirtschaftsförderung": "Economic promotion",
                "Energieversorgung": "Energy suppliers",
                "Regionalsprecher": "Regional spokesperson",
                "Bauleitplanung": "Land use planning",
                "Energiegenossenschaft": "Energy co-operatives",
                "Energiewirtschaft": "Energy industry",
                "Solarenergie": "Solar energy associations",
            },
            "landscapes": {
                "RTL": "provision of space for recreation,\ntourism, and leisure",
                "LAS": "place of aesthetic\nlandscape perception",
                "AGR": "agricultural land use",
                "FOR": "forestal land use",
                "RAW": "extraction of\n(mineral) raw materials",
                "TIF": "provision of mobility\nand infrastructure",
                "HIS": "archive of the cultural history\nand architectural heritage",
                "RES": "provision of\nsettlement areas",
                "ECO": "ecological services",
                "PRO": "provision of habitats\nfor animal and plant species",
                "WAT": "regulation of\nthe water cycle",
            },
        },
        "de": {
            "category": {
                "Zivilgesellschaft": "Zivilgesellschaft",
                "Interessenvertretung": "Interessenvertretung",
                "Kommunalpolitik": "Kommunalpolitik",
                "Kommunalverwaltung": "Kommunalverwaltung",
                "Landesverwaltung": "Landesverwaltung",
                "Landespolitik": "Landespolitik",
                "Regionalpolitik": "Regionalpolitik",
                "Wirtschaft": "Wirtschaft",
            },
            "field": {
                "Bürgerinitiative": "Bürgerinitiative",
                "Wirtschaftsverband": "Wirtschaftsverband",
                "Bürgermeister": "Bürgermeister",
                "Wasserwirtschaft": "Wasserwirtschaft",
                "Natur- und Artenschutz": "Natur- und Artenschutz",
                "Landwirtschaft": "Landwirtschaft",
                "Sportverein": "Sportverein",
                "Landschaftspflege": "Landschaftspflege",
                "Regionalmanagement": "Regionalmanagement",
                "Umwelt- und Klimaschutz": "Umwelt- und Klimaschutz",
                "Windenergie": "Windenergieverbände",
                "Projektentwicklung": "Projektentwicklung",
                "Fraktionssprecher Energie": "Fraktionssprecher Energie",
                "Denkmalschutz": "Denkmalschutz",
                "Tourismus": "Tourismus",
                "Agrargenossenschaft": "Agrargenossenschaft",
                "Forstwirtschaft": "Forstwirtschaft",
                "Wirtschaftsförderung": "Wirtschaftsförderung",
                "Energieversorgung": "Energieversorgung",
                "Regionalsprecher": "Regionalsprecher",
                "Bauleitplanung": "Bauleitplanung",
                "Energiegenossenschaft": "Energiegenossenschaft",
                "Energiewirtschaft": "Energiewirtschaft",
                "Solarenergie": "Solarenergieverbände",
            },
            "landscapes": {
                "RTL": "Bereitstellung von Raum\nfür Erholung, Tourismus und Freizeit",
                "LAS": "Ort ästhetischer\nLandschaftswahrnehmung",
                "AGR": "Landwirtschaftliche Nutzung",
                "FOR": "Forstwirtschaftliche Nutzung",
                "RAW": "Gewinnung von\n(mineralischen) Rohstoffen",
                "TIF": "Bereitstellung von Mobilität\nund Infrastruktur",
                "HIS": "Archiv der Kulturgeschichte\nund des baulichen Erbes",
                "RES": "Bereitstellung von\nSiedlungsflächen",
                "ECO": "Ökologische Leistungen",
                "PRO": "Bereitstellung von Lebensräumen\nfür Tier- und Pflanzenarten",
                "WAT": "Regulierung des\nWasserkreislaufes",
            },
        },
    }

    ###DATA ANALYSIS###

    attributes_dict: Dict[str, str] = {
        "ID": "ID",
        "attribute_1": "stakeholder",
        "attribute_2": "category",
        "attribute_3": "field",
        "attribute_4": "region",
        "attribute_12": "place",
    }

    energy_transition_dict: Dict[str, str] = {
        "EE1_SQ001": "What is your personal attitude towards the energy transition in Germany?",
        "EE1_SQ002": "What is your personal attitude towards the energy transition in the region?",
        "EE1_SQ003": "To what extent have you been involved with the energy transition in the region?",
        "EE1_SQ004": "How do you think the energy transition will affect the landscape in your immediate neighbourhood?",
        "EE1_SQ005": "How would you assess a change in the landscape in your immediate neighbourhood as a result of the energy transition?",
    }

    energy_sources_dict: Dict[str, str] = {
        "EE2_SQ001": "gas",
        "EE2_SQ002": "coal",
        "EE2_SQ003": "oil",
        "EE2_SQ004": "nuclear power",
        "EE2_SQ005": "wind energy",
        "EE2_SQ006": "solar energy",
        "EE2_SQ007": "biomass",
        "EE2_SQ008": "hydropower",
        "EE2_SQ009": "geothermal energy",
        "EE2_SQ010": "no answer",
    }

    energy_transition_statements_dict: Dict[str, str] = {
        "EE3_SQ001": "Implementing the energy transition in Germany is a necessity.",
        "EE3_SQ002": "Implementing the energy transition in the region is a necessity.",
        "EE3_SQ003": "I think that the energy transition can be implemented in Germany in line with the government's targets.",
        "EE3_SQ004": "I think that the energy transition can be implemented in the region in line with the government's targets.",
        "EE3_SQ005": "I am willing to accept changes to the landscape in my immediate neighbourhood so that the energy transition can be achieved.",
    }

    expansion_dict: Dict[str, str] = {
        "EE4_SQ001": "pace of expansion of renewable energies in the region",
        "EE4_SQ002": "public participation opportunities in the planning of renewable energies in the region",
        "EE4_SQ003": "current allocation and use of space for renewable energies in the region",
    }

    law_dict: Dict[str, str] = {
        "EE6_SQ001": "How should the legal framework for the planning of renewable energies be organised?"
    }

    siting_dict: Dict[str, str] = {
        "EE7_SQ001": "At what level should the siting of renewable energies be decided?",
        "EE7_SQ002": "Who should be the executing agencies for renewable energy projects?",
    }

    siting_statements_dict: Dict[str, str] = {
        "EE8_SQ001": "I think it is right how the siting of renewable energies is currently being organised.",
        "EE8_SQ002": "I have sufficient access to information on the siting process of renewable energies.",
        "EE8_SQ003": "The process of choosing a site for renewable energies is transparent and comprehensible for me.",
    }

    landscapes_dict: Dict[str, str] = {
        "W3_SQ001": "provision of space for recreation,\ntourism, and leisure",
        "W3_SQ002": "place of aesthetic\nlandscape perception",
        "W4_SQ001": "agricultural land use",
        "W4_SQ002": "forestal land use",
        "W4_SQ003": "extraction of\n(mineral) raw materials",
        "W4_SQ004": "provision of mobility\nand infrastructure",
        "W4_SQ005": "archive of the cultural history\nand architectural heritage",
        "W5_SQ001": "provision of\nsettlement areas",
        "W8_SQ001": "ecological services",
        "W8_SQ002": "provision of habitats\nfor animal and plant species",
        "W8_SQ003": "regulation of\nthe water cycle",
        "PV3_SQ001": "provision of space for recreation,\ntourism, and leisure",
        "PV3_SQ002": "place of aesthetic\nlandscape perception",
        "PV4_SQ001": "agricultural land use",
        "PV4_SQ002": "forestal land use",
        "PV4_SQ003": "extraction of\n(mineral) raw materials",
        "PV4_SQ004": "provision of mobility\nand infrastructure",
        "PV4_SQ005": "archive of the cultural history\nand architectural heritage",
        "PV5_SQ001": "provision of\nsettlement areas",
        "PV8_SQ001": "ecological services",
        "PV8_SQ002": "provision of habitats\nfor animal and plant species",
        "PV8_SQ003": "regulation of\nthe water cycle",
    }

    pairwise_dict: Dict[str, str] = {
        "W3_SQ001": "rtl_wind",
        "W3_SQ002": "las_wind",
        "W4_SQ001": "agr_wind",
        "W4_SQ002": "for_wind",
        "W4_SQ003": "raw_wind",
        "W4_SQ004": "tif_wind",
        "W4_SQ005": "his_wind",
        "W5_SQ001": "res_wind",
        "W8_SQ001": "eco_wind",
        "W8_SQ002": "pro_wind",
        "W8_SQ003": "wat_wind",
        "PV3_SQ001": "rtl_pv",
        "PV3_SQ002": "las_pv",
        "PV4_SQ001": "agr_pv",
        "PV4_SQ002": "for_pv",
        "PV4_SQ003": "raw_pv",
        "PV4_SQ004": "tif_pv",
        "PV4_SQ005": "his_pv",
        "PV5_SQ001": "res_pv",
        "PV8_SQ001": "eco_pv",
        "PV8_SQ002": "pro_pv",
        "PV8_SQ003": "wat_pv",
    }

    codes_dict: Dict[str, str] = {
        "W3_SQ001": "RTL",
        "W3_SQ002": "LAS",
        "W4_SQ001": "AGR",
        "W4_SQ002": "FOR",
        "W4_SQ003": "RAW",
        "W4_SQ004": "TIF",
        "W4_SQ005": "HIS",
        "W5_SQ001": "RES",
        "W8_SQ001": "ECO",
        "W8_SQ002": "PRO",
        "W8_SQ003": "WAT",
        "PV3_SQ001": "RTL",
        "PV3_SQ002": "LAS",
        "PV4_SQ001": "AGR",
        "PV4_SQ002": "FOR",
        "PV4_SQ003": "RAW",
        "PV4_SQ004": "TIF",
        "PV4_SQ005": "HIS",
        "PV5_SQ001": "RES",
        "PV8_SQ001": "ECO",
        "PV8_SQ002": "PRO",
        "PV8_SQ003": "WAT",
    }

    landscapes_cluster_labels_dict_codes: Dict[int, str] = {
        "en": {
            0: "RTL",
            1: "LAS",
            2: "AGR",
            3: "FOR",
            4: "RAW",
            5: "RES",
            6: "TIF",
            7: "HIS",
            8: "ECO",
            9: "PRO",
            10: "WAT",
            11: "RTL",
            12: "LAS",
            13: "AGR",
            14: "FOR",
            15: "RAW",
            16: "RES",
            17: "TIF",
            18: "HIS",
            19: "ECO",
            20: "PRO",
            21: "WAT",
        },
        "de": {
            0: "RTL",
            1: "LAS",
            2: "AGR",
            3: "FOR",
            4: "RAW",
            5: "RES",
            6: "TIF",
            7: "HIS",
            8: "ECO",
            9: "PRO",
            10: "WAT",
            11: "RTL",
            12: "LAS",
            13: "AGR",
            14: "FOR",
            15: "RAW",
            16: "RES",
            17: "TIF",
            18: "HIS",
            19: "ECO",
            20: "PRO",
            21: "WAT",
        },
    }

    gis_dict: Dict[str, str] = {
        "provision of space for recreation,\ntourism, and leisure": "RTL",
        "place of aesthetic\nlandscape perception": "LAS",
        "agricultural land use": "AGR",
        "forestal land use": "FOR",
        "extraction of\n(mineral) raw materials": "RAW",
        "provision of mobility\nand infrastructure": "TIF",
        "archive of the cultural history\nand architectural heritage": "HIS",
        "provision of\nsettlement areas": "RES",
        "ecological services": "ECO",
        "provision of habitats\nfor animal and plant species": "PRO",
        "regulation of\nthe water cycle": "WAT",
    }

    renewables_dict: Dict[str, str] = {
        "W1_SQ001": "How important is the increased expansion of renewable energy facilities in the region?",
        "W1_SQ002": "To what extent have you been involved with the expansion of renewable energy facilities in the region?",
        "W1_SQ003": "How do you rate the aesthetics of an renewable energy facility?",
        "W1_SQ004": "How do you rate the aesthetics of landscapes in which renewable energy facilities are installed?",
        "PV1_SQ001": "How important is the increased expansion of renewable energy facilities in the region?",
        "PV1_SQ002": "To what extent have you been involved with the expansion of renewable energy facilities in the region?",
        "PV1_SQ003": "How do you rate the aesthetics of an renewable energy facility?",
        "PV1_SQ004": "How do you rate the aesthetics of landscapes in which renewable energy facilities are installed?",
    }

    renewables_expansion_dict: Dict[str, str] = {
        "W2_SQ001": "pace of expansion of wind/solar in the region",
        "W2_SQ002": "public participation opportunities in the planning of wind/solar in the region",
        "W2_SQ003": "current allocation and use of space for wind/solar in the region",
        "PV2_SQ001": "pace of expansion of wind/solar in the region",
        "PV2_SQ002": "public participation opportunities in the planning of wind/solar in the region",
        "PV2_SQ003": "current allocation and use of space for wind/solar in the region",
    }

    slices: Dict[str, np.ndarray] = {
        "energy_transition": np.r_[0:5, -5:0],
        "energy_sources": np.r_[5:14, -5:0],
        "energy_transition_statements": np.r_[15:20, -5:0],
        "expansion": np.r_[20:23, -5:0],
        "law": np.r_[24:25, -5:0],
        "siting": np.r_[25:27, -5:0],
        "siting_statements": np.r_[27:30, -5:0],
        "landscapes": np.r_[37:45, 47:50, 57:65, 67:70, -5:0],
        "renewables": np.r_[30:34, 50:54, -5:0],
        "renewables_expansion": np.r_[34:37, 54:57, -5:0],
        "complete": np.r_[0:79],
    }

    wind_order_questions_ls = [
        "W3_SQ001",
        "W3_SQ002",
        "W4_SQ001",
        "W4_SQ002",
        "W4_SQ003",
        "W5_SQ001",
        "W4_SQ004",
        "W4_SQ005",
        "W8_SQ001",
        "W8_SQ002",
        "W8_SQ003",
    ]
    pv_order_questions_ls = [
        "PV3_SQ001",
        "PV3_SQ002",
        "PV4_SQ001",
        "PV4_SQ002",
        "PV4_SQ003",
        "PV5_SQ001",
        "PV4_SQ004",
        "PV4_SQ005",
        "PV8_SQ001",
        "PV8_SQ002",
        "PV8_SQ003",
    ]

    order_questions_ls = [
        "W3_SQ001",
        "W3_SQ002",
        "W4_SQ001",
        "W4_SQ002",
        "W4_SQ003",
        "W5_SQ001",
        "W4_SQ004",
        "W4_SQ005",
        "W8_SQ001",
        "W8_SQ002",
        "W8_SQ003",
        "PV3_SQ001",
        "PV3_SQ002",
        "PV4_SQ001",
        "PV4_SQ002",
        "PV4_SQ003",
        "PV5_SQ001",
        "PV4_SQ004",
        "PV4_SQ005",
        "PV8_SQ001",
        "PV8_SQ002",
        "PV8_SQ003",
    ]

    ###STATISTICAL ANALYSIS###

    ###CLUSTER###

    valid_linkage_methods: Set[str] = {
        "single",
        "complete",
        "average",
        "centroid",
        "median",
        "ward",
        "weighted",
    }

    #####METHODS#####

    ###TRANSLATE###

    def translate(
        self,
        label_set: str,
        key: str,
        **kwargs: Union[str, int, float],
    ) -> str:
        template = self.translations[self.language][label_set][key]

        # If language is German, use comma as decimal separator
        if self.language == "de":
            # Keep float values as is and format them normally
            float_kwargs = {}
            for k, v in kwargs.items():
                if isinstance(v, (int, float)):
                    # Store original float values separately for formatting
                    float_kwargs[k] = v
                else:
                    float_kwargs[k] = v

            # Format using the original template
            formatted_template = template.format(**float_kwargs)

            # Replace '.' with ',' in the final formatted string for German
            formatted_template = formatted_template.replace(".", ",")

            return formatted_template

        else:
            # For English or other languages, just format as usual
            return template.format(**kwargs)

    def set_language(
        self,
        language: str,
    ) -> None:
        if language in self.translations:
            self.language = language
            # Optional: Set locale if needed
            if language == "de":
                try:
                    locale.setlocale(locale.LC_ALL, "de_DE")
                except locale.Error:
                    print("Locale 'de_DE' not supported on this system.")
            else:
                locale.setlocale(locale.LC_ALL, "en_US")
        else:
            raise ValueError(f"Language '{language}' is not supported.")

    ###LQ###

    def read_xlsx(self) -> Optional[pd.DataFrame]:
        try:
            df = pd.read_excel(self.filepaths["lq_table"], header=0, usecols="A:P")
            return df
        except Exception as e:
            print(f"Error loading data: {e}")
            return None

    def fill_columns(
        self,
        mindex: bool = False,
        printer: bool = False,
    ) -> None:
        columns_to_fill = [
            "Landschaftsqualitäten",
            "LQ",
            "LQ_TEXT",
            "Landschaftsleistung",
            "LS",
            "LS_TEXT",
        ]
        self.lq_df[columns_to_fill] = self.lq_df[
            columns_to_fill
        ].ffill()  # forward fill the columns, assign the filled columns back to original df

        if printer:
            print(f"Filled Dataframe for region {self.region}:\n{self.lq_df}\n")

        # optional setting of a multiindex for the dataframe (is not necessary as of now for the next steps, can be used for a better overview of the table)
        if mindex:
            self.lq_df = self.lq_df.set_index(columns_to_fill)

    def get_area_codes_restriction(
        self,
        printer: bool = False,
    ) -> Dict[str, Dict[str, List[int]]]:
        area_code_columns = [
            x for x in self.lq_df.columns if x.startswith(tuple(self.energy))
        ]

        area_codes = {
            e: {
                col.split("_")[-1]: self.lq_df[self.lq_df[col].notnull()]["AREA_CODE"]
                .unique()
                .tolist()
                for col in area_code_columns
                if e in col
            }
            for e in self.energy
        }

        if printer:
            print(f"Area codes for region {self.region}:\n\n{area_codes}\n")

        return area_codes

    def create_lq_names_dict(
        self,
        printer: bool = False,
    ) -> Dict[str, str]:
        lq_names_dict = {}
        for lq in self.valid_lq:
            name = self.lq_df.loc[
                self.lq_df["LQ_TEXT"] == lq, "Landschaftsqualitäten"
            ].iloc[0]
            lq_names_dict[lq] = name

        if printer:
            print(
                f"Names for LQ from Table for region {self.region}: \n{lq_names_dict}\n"
            )

        return lq_names_dict

    def create_ls_names_dict(
        self,
        printer: bool = False,
    ) -> Dict[str, str]:
        ls_names_dict = {}
        for ls in self.valid_ls:
            name = self.lq_df.loc[
                self.lq_df["LS_TEXT"] == ls, "Landschaftsleistung"
            ].iloc[0]
            ls_names_dict[ls] = name

        if printer:
            print(
                f"Names for LQ from Table for region {self.region}: \n{ls_names_dict}\n"
            )

        return ls_names_dict

    def create_ac_names_dict(
        self,
        printer: bool = False,
    ) -> Dict[str, str]:
        ac_names_dict = {}
        for ac in self.valid_ac:
            name = self.lq_df.loc[self.lq_df["AREA_CODE"] == ac, "AREA_TEXT"].iloc[0]
            ac_names_dict[ac] = name

        if printer:
            print(
                f"Names for LQ from Table for region {self.region}: \n{ac_names_dict}\n"
            )

        return ac_names_dict

    def get_color_codes(
        self,
        printer: bool = False,
    ) -> Dict[str, Dict[str, Dict[int, str]]]:
        lq_list = self.lq_df["LQ_TEXT"].unique().tolist()
        ls_list = self.lq_df["LS_TEXT"].unique().tolist()
        area_codes = self.lq_df["AREA_CODE"].unique().tolist()
        color_codes_list = self.lq_df["COLOR_CODE"].astype(str).tolist()

        color_dict = {
            lq: {
                ls: {
                    ac: cc
                    for ac in area_codes
                    if ac
                    in self.lq_df.loc[self.lq_df["LS_TEXT"] == ls, "AREA_CODE"]
                    .unique()
                    .tolist()
                    for cc in color_codes_list
                    if cc
                    in self.lq_df.loc[
                        self.lq_df["AREA_CODE"] == ac, "COLOR_CODE"
                    ].tolist()
                }
                for ls in ls_list
                if ls
                in self.lq_df.loc[self.lq_df["LQ_TEXT"] == lq, "LS_TEXT"]
                .unique()
                .tolist()
            }
            for lq in lq_list
        }

        if printer:
            print(
                f"Extracted color codes from Table for region {self.region}: \n{color_dict}\n"
            )

        return color_dict

    def create_lq_dict(
        self,
        printer: bool = False,
    ) -> Dict[str, Dict[str, Dict[int, str]]]:
        lq_list = self.lq_df["LQ_TEXT"].unique().tolist()
        ls_list = self.lq_df["LS_TEXT"].unique().tolist()
        area_codes = self.lq_df["AREA_CODE"].unique().tolist()

        lq_dict = {
            lq: {
                ls: {
                    ac: shp
                    for ac in area_codes
                    if ac
                    in self.lq_df.loc[self.lq_df["LS_TEXT"] == ls, "AREA_CODE"]
                    .unique()
                    .tolist()
                    for shp in self.shapes_list
                    if str(ac) in shp
                }
                for ls in ls_list
                if ls
                in self.lq_df.loc[self.lq_df["LQ_TEXT"] == lq, "LS_TEXT"]
                .unique()
                .tolist()
            }
            for lq in lq_list
        }
        if printer:
            print(f"LQ Dictionary for region {self.region}:\n{lq_dict}\n")
        return lq_dict

    def create_ls(
        self,
        shapes_to_create: List[str] = None,
        save: bool = True,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        if shapes_to_create and not set(shapes_to_create).issubset(self.valid_ls):
            invalid_shapes = [
                shape for shape in shapes_to_create if shape not in self.valid_ls
            ]
            raise ValueError(
                f"Invalid shape(s): {', '.join(invalid_shapes)}. Valid shapes are: {', '.join(self.valid_ls)}."
            )

        for ls_dict in self.lq_dict.values():
            # If `shapes_to_create` is None, process all shapes
            # Otherwise, process only the shapes in `shapes_to_create`
            for ls, shape_dict in ls_dict.items():
                if shapes_to_create and ls not in shapes_to_create:
                    continue
                save_fn = f"{self.outpaths['ls']}{ls}.shp"
                title = f"{ls} in {self.region}"
                if not self.overwrite_check(save_fn, silent, overwrite, overwrite_all):
                    shp = gpd.read_file(save_fn)
                    if plotter:
                        self.quick_plot("shape", shp, title)
                    continue

                print(f"Creating file {save_fn.split('/')[-1]}...")
                start_time = time.perf_counter()
                shp = gpd.pd.concat(
                    [
                        gpd.read_file(filepath).to_crs(self.crs)
                        for filepath in shape_dict.values()
                    ]
                )
                shp = shp.drop(columns=["Shape_Area", "Shape_Leng"])
                if plotter:
                    self.quick_plot("shape", shp, title)
                if save:
                    self.check_existing_directory(self.outpaths["ls"])
                    shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")
                print(
                    f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
                )

    def create_lq(
        self,
        shapes_to_create: List[str] = None,
        save: bool = True,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        if shapes_to_create and not set(shapes_to_create).issubset(self.valid_lq):
            invalid_shapes = [
                shape for shape in shapes_to_create if shape not in self.valid_lq
            ]
            raise ValueError(
                f"Invalid shape(s): {', '.join(invalid_shapes)}. Valid shapes are: {', '.join(self.valid_lq)}."
            )

        for lq, ls_dict in self.lq_dict.items():
            # If `shapes_to_create` is None, process all shapes
            # Otherwise, process only the shapes in `shapes_to_create`
            if shapes_to_create and lq not in shapes_to_create:
                continue
            save_fn = f"{self.outpaths['lq']}{lq}.shp"
            title = f"{lq} in {self.region}"
            if not self.overwrite_check(
                save_fn,
                silent,
                overwrite,
                overwrite_all,
            ):
                shp = gpd.read_file(save_fn)
                if plotter:
                    self.quick_plot("shape", shp, title)
                continue

            print(f"Creating file {save_fn.split('/')[-1]}...")
            start_time = time.perf_counter()
            shp = gpd.pd.concat(
                [
                    gpd.read_file(filepath).to_crs(self.crs)
                    for shape_dict in ls_dict.values()
                    for filepath in shape_dict.values()
                ]
            )
            shp = shp.drop(columns=["Shape_Area", "Shape_Leng"])
            if plotter:
                self.quick_plot("shape", shp, title)
            if save:
                self.check_existing_directory(self.outpaths["lq"])
                shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")
            print(
                f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
            )

    def create_full_lq(
        self,
        save: bool = True,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        save_fn = f"{self.outpaths['full']}LQ.shp"
        title = f"LQ for {self.region}"
        if not self.overwrite_check(save_fn, silent, overwrite, overwrite_all):
            shp = gpd.read_file(save_fn)
            if plotter:
                self.quick_plot("shape", shp, title)
            return shp

        print(f"Creating file {save_fn.split('/')[-1]}...")
        start_time = time.perf_counter()
        shp = gpd.pd.concat(
            [
                gpd.read_file(filepath).to_crs(self.crs)
                for ls_dict in self.lq_dict.values()
                for shape_dict in ls_dict.values()
                for filepath in shape_dict.values()
                if "EXC" not in filepath
            ]
        )
        shp = shp.drop(columns=["Shape_Area", "Shape_Leng"])
        if plotter:
            self.quick_plot("shape", shp, title)
        if save:
            self.check_existing_directory(self.outpaths["full"])
            shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")
        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )
        return shp

    def create_all(
        self,
        save: bool = True,
        plotter: bool = False,
        silent: bool = True,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        start_time = time.perf_counter()
        self.create_ls(
            shapes_to_create=None,
            save=save,
            plotter=plotter,
            silent=silent,
            overwrite=overwrite,
            overwrite_all=overwrite_all,
        )
        self.create_lq(
            shapes_to_create=None,
            save=save,
            plotter=plotter,
            silent=silent,
            overwrite=overwrite,
            overwrite_all=overwrite_all,
        )
        self.create_full_lq(
            save=save,
            plotter=plotter,
            silent=silent,
            overwrite=overwrite,
            overwrite_all=overwrite_all,
        )
        end_time = time.perf_counter()
        print(f"{self.short} completed in: {end_time - start_time:0.2f}s")

    ###DATA ANALYSIS###

    def read_csv(self) -> Optional[pd.DataFrame]:
        """Reads the CSV file and processes it into a DataFrame."""
        try:
            df = pd.read_csv(
                filepath_or_buffer=self.filepaths["csv"], sep=",", header=0, index_col=0
            )
            df.rename(columns=self.attributes_dict, inplace=True)
            df.index.name = "ID"
            return df
        except Exception as e:
            print(f"Error loading data: {e}")
            return None

    def get_count(
        self,
        column: str,
        index_column: str = None,
        printer: bool = False,
    ) -> Optional[pd.Series]:
        """Returns the value counts for a specified column."""
        if column not in self.valid_columns:
            raise ValueError(
                f"Invalid value for column: {column}.\n\nExpected one of {self.valid_columns}"
            )

        if index_column is not None and index_column not in self.valid_columns:
            raise ValueError(
                f"Invalid value for index_column: {index_column}.\n\nExpected one of {self.valid_columns}"
            )
        if self.df_survey is not None:
            if index_column:
                count = self.df_survey.groupby(index_column)[column].value_counts()
            else:
                count = self.df_survey[column].value_counts()
            if printer:
                print(
                    f"Value count for column '{column}' in region {self.region}:\n{count}"
                )
            return count
        return None

    def slice_data(
        self,
        slice_name: str,
        printer: bool = False,
    ) -> pd.DataFrame:
        """Returns a sliced DataFrame based on the provided slice name."""
        if slice_name not in self.slices:
            raise ValueError(
                f"Invalid value for slice_name: {slice_name}.\n\nExpected one of {list(self.slices.keys())}"
            )
        df_sliced = self.df_survey.iloc[:, self.slices[slice_name].tolist()].copy()
        if printer:
            print(
                f"Sliced dataframe for slice '{slice_name}' in region {self.region}:\n{df_sliced}\n"
            )
        return df_sliced

    def melt_data(
        self,
        slice_name: str,
        printer: bool = False,
    ) -> pd.DataFrame:
        """Melts the data for the specified slice name."""
        df_survey_sliced = self.slice_data(slice_name)
        df_melted = pd.melt(
            df_survey_sliced.reset_index(),
            id_vars=[*self.attributes_dict.values()],
            var_name=slice_name,
            value_name="values",
        )
        df_melted["energy"] = np.where(
            df_melted[slice_name].str.contains("W"),
            "wind",
            np.where(df_melted[slice_name].str.contains("PV"), "pv", ""),
        )
        df_melted[slice_name] = df_melted[slice_name].map(
            getattr(self, slice_name + "_dict")
        )
        if printer:
            print(
                f"Melted dataframe for slice '{slice_name}' in region {self.region}:\n{df_melted}\n"
            )
        return df_melted

    def melt_drop_na(
        self,
        slice_name: str,
    ) -> pd.DataFrame:
        """Melts the data and drops rows with NA values."""
        df_melted = self.melt_data(slice_name)
        return df_melted.dropna(subset=["values"])

    def get_clean_data_landscapes(
        self,
        type: str,
    ) -> pd.DataFrame:
        if type == "wide":
            return self.slice_data("landscapes").drop(
                columns=[
                    k for k in list(self.attributes_dict.values()) if "ID" not in k
                ]
            )
        if type == "long":
            df = self.melt_data("landscapes").drop(
                columns=[
                    k for k in list(self.attributes_dict.values()) if "ID" not in k
                ]
            )
            df["landscapes"] = df["landscapes"].replace(self.gis_dict)
            df["region"] = self.region
            return df

    def subset_id(
        self,
        column: str,
        printer: bool = False,
    ) -> Dict[str, List[str]]:
        """Returns a dictionary of IDs for each value in a specified column."""
        if column not in self.valid_columns:
            raise ValueError(
                f"Invalid value for column: {column}.\n\nExpected one of {self.valid_columns}"
            )

        # Group by the specified column
        grouped = self.df_survey.groupby(column)

        # Create the subset_id_dict by using a dictionary comprehension
        subset_id_dict = {
            group_name: df.index.get_level_values("ID").unique().astype(str).tolist()
            for group_name, df in grouped
        }
        if printer:
            print(
                f"ID dictionary for column '{column}' in region {self.region}:\n{subset_id_dict}\n"
            )
        return subset_id_dict

    def subset_data_by_value(
        self,
        column: str,
        subset_value: str,
        slice_name: str,
        printer: bool = False,
    ) -> Union[pd.DataFrame, List[str]]:
        """Returns a subset of data for a specific column and value, and a list of IDs."""
        if column not in self.valid_columns:
            raise ValueError(
                f"Invalid value for column: {column}.\n\nExpected one of {self.valid_columns}"
            )
        valid_subset_values = self.df_survey[column].unique()
        if subset_value not in valid_subset_values:
            raise ValueError(
                f"Invalid value for subset_value: {subset_value}.\n\nExpected one of {valid_subset_values}"
            )

        df_melted = self.melt_data(slice_name)
        df_subset = df_melted[df_melted[column] == subset_value]
        subset_id_list = df_subset["ID"].astype(str).unique().tolist()

        if printer:
            print(
                f"Dataframe for {subset_value} in column '{column}' for region {self.region}:\n{df_subset}\n"
            )
            print(
                f"ID list for {subset_value} in column '{column}': {subset_id_list}\n"
            )
        return df_subset, subset_id_list

    def get_mean_per_landscape_and_energy(
        self,
        group_by: str,
        printer: bool = False,
        save: bool = False,
    ) -> Optional[pd.DataFrame]:
        """Returns the mean value per landscape and energy grouped by the specified column."""
        if group_by not in ["field", "category"]:
            raise ValueError(
                f"Invalid value for group_by: {group_by}.\n\nExpected 'field' or 'category'"
            )

        df = self.melt_data("landscapes")
        # Group by the specified column, landscape, and energy, then calculate the mean
        mean_values = (
            df.groupby([group_by, "landscapes", "energy"])["values"]
            .mean()
            .reset_index()
        )

        if printer:
            print(
                f"Mean values per landscape and energy grouped by '{group_by}' in region {self.region}:\n{mean_values}"
            )
        if save:
            mean_values.to_excel(
                f"{self.outpaths['excel']}{self.short}_mean_values_landscape_energy.xlsx"
            )

        return mean_values

    ###STATISTICAL ANALYSIS###

    def correlation_tests(
        self,
        other_region=None,
    ):
        other_region = lauspree if self.short == "ingo" else ingo

        self_df = self.get_clean_data_landscapes(type="long")
        other_df = other_region.get_clean_data_landscapes(type="long")
        df = pd.concat([self_df, other_df])
        df["landscapes"] = pd.Categorical(df["landscapes"])

        mean_ratings = (
            df.groupby(["energy", "landscapes", "region"])["values"]
            .mean()
            .unstack()  # puts regions in columns
            .dropna()  # drop landscapes not rated in both regions
        )

        for energy, subset in mean_ratings.groupby(level=0):  # energy is in index
            data = subset.droplevel(0)  # drop energy from index

            x = data[self.region]
            y = data[other_region.region]

            # compute correlation measures
            r_pearson, p_pearson = pearsonr(x, y)
            r_spearman, p_spearman = spearmanr(x, y)
            r_kendall, p_kendall = kendalltau(x, y)

            plt.figure(figsize=(5, 4))
            sns.scatterplot(x=x, y=y)
            sns.regplot(x=x, y=y, scatter=False, color="gray")
            plt.title(
                f"{energy} – mean suitability per landscape\n{self.region} vs {other_region.region}"
                + f"\n\nPearson r = {r_pearson:.2f} (p = {self.format_p(p_pearson)})"
                + f"\nSpearman ρ = {r_spearman:.2f} (p = {self.format_p(p_spearman)})"
                + f"\nKendall τ = {r_kendall:.2f} (p = {self.format_p(p_kendall)})"
            )

            plt.xlabel(f"{self.region} mean")
            plt.ylabel(f"{other_region.region} mean")
            plt.tight_layout()
            plt.show()

            print(
                f"Correlation measure results for comparing means between {self.region} and {other_region.region} and energy type {energy}:"
            )
            print(
                f"Pearson r = {r_pearson:.2f} (p = {self.format_p(p_pearson)})"
                + f"\nSpearman ρ = {r_spearman:.2f} (p = {self.format_p(p_spearman)})"
                + f"\nKendall τ = {r_kendall:.2f} (p = {self.format_p(p_kendall)})\n"
            )

    def mann_whitney_u_test(
        self,
        energy: str,
        input_data: str,
        alternative: str = "two-sided",
        method: str = "asymptotic",
        apply_correction: bool = True,
        correction_method: str = "fdr_bh",
        other_region=None,
        save: bool = True,
        p_formatter: bool = True,
        printer: bool = False,
    ) -> pd.DataFrame:
        other_region = lauspree if self.short == "ingo" else ingo
        results = []

        # Combine and filter data based on input_data
        if input_data == "region":
            combined_df = pd.concat(
                [
                    self.get_clean_data_landscapes(type="long"),
                    other_region.get_clean_data_landscapes(type="long"),
                ],
                ignore_index=True,
            )
            data = combined_df[combined_df["energy"] == energy]
            group_col = "region"
            group1, group2 = self.region, other_region.region
        elif input_data == "cluster":
            data = self.reshape_cluster_to_long()
            data = data[data["energy"] == energy].copy()
            group_col = "cluster"
            group1, group2 = 0, 1
        else:
            raise ValueError("Invalid input_data. Expected 'region' or 'cluster'.")

        # Perform Mann-Whitney U test for each landscape
        for landscape in self.valid_ls_survey:
            data0 = data[
                (data[group_col] == group1) & (data["landscapes"] == landscape)
            ]["values"].dropna()
            data1 = data[
                (data[group_col] == group2) & (data["landscapes"] == landscape)
            ]["values"].dropna()

            n1, n2 = len(data0), len(data1)

            if n1 == 0 or n2 == 0:
                continue

            stat, p = mannwhitneyu(data0, data1, alternative=alternative, method=method)

            # Compute z-score from U
            mean_U = n1 * n2 / 2
            std_U = np.sqrt(n1 * n2 * (n1 + n2 + 1) / 12)
            z = (stat - mean_U) / std_U

            # Compute effect size
            N = n1 + n2
            r = z / np.sqrt(N)

            # Normal-approx CI for r
            se_r = 1 / np.sqrt(N)
            ci_lower = r - 1.96 * se_r
            ci_upper = r + 1.96 * se_r

            results.append(
                (
                    landscape,
                    stat,
                    p,
                    r,
                    ci_lower,
                    ci_upper,
                    n1,
                    n2,
                    data0.mean(),
                    data0.median(),
                    data0.std(),
                    data1.mean(),
                    data1.median(),
                    data1.std(),
                )
            )

        # Unpack and correct p-values
        (
            cols,
            stats,
            pvals,
            rs,
            ci_lowers,
            ci_uppers,
            n1s,
            n2s,
            mean1s,
            median1s,
            sd1s,
            mean2s,
            median2s,
            sd2s,
        ) = zip(*results)

        if apply_correction:
            reject, pvals_corrected, _, alphacBonf = multipletests(
                pvals,
                alpha=0.05,
                method=correction_method,
                is_sorted=False,
            )
        else:
            pvals_corrected = pvals

        if printer:
            # APA-style output
            print(
                f"\n--- Mann–Whitney U tests per variable for {energy} and regions {self.region} & {other_region.region} ---"
            )
            if apply_correction:
                print(f"\n--- correction by {correction_method} ---\n")
            for col, stat, p_corr in zip(cols, stats, pvals_corrected):
                print(f"{col}: U = {int(stat)}, p = {self.format_p(p_corr)}")
            if apply_correction:
                print(f"Rejection matrix: {reject}")
            if apply_correction and correction_method in ("bonferroni", "b", "bonf"):
                print(f"Corrected alpha for Bonferroni method: {alphacBonf}")

        # Create a single CI column as string: [lower, upper]
        ci_formatted = [
            (
                f"[{round(max(-1, cil), 3)}, {round(min(1, cih), 3)}]"
                if not (np.isnan(cil) or np.isnan(cih))
                else np.nan
            )
            for cil, cih in zip(ci_lowers, ci_uppers)
        ]

        # Create DataFrame from results
        results_df = pd.DataFrame(
            {
                "landscapes": cols,
                "energy": energy,
                "pair1": group1,
                "n1": n1s,
                "mean1": [round(m, 1) for m in mean1s],
                "median1": [int(round(m)) for m in median1s],
                "SD1": [round(s, 1) for s in sd1s],
                "pair2": group2,
                "n2": n2s,
                "mean2": [round(m, 1) for m in mean2s],
                "median2": [int(round(m)) for m in median2s],
                "SD2": [round(s, 1) for s in sd2s],
                "U-statistic": [f"{int(stat)}" for stat in stats],
                "effect size (r)": [
                    round(r, 3) if not np.isnan(r) else np.nan for r in rs
                ],
                "95% CI": ci_formatted,
                "p value": pvals_corrected,
            }
        )

        if p_formatter:
            results_df["p value"] = results_df["p value"].apply(self.format_p)

        save_fn = (
            f"{self.outpaths['excel']}statistic_tests/MWU_{input_data}_{energy}.xlsx"
            if input_data == "region"
            else f"{self.outpaths['excel']}statistic_tests/MWU_{self.region}_{input_data}_{energy}.xlsx"
        )
        self.check_existing_directory(save_fn)
        if save:
            results_df.to_excel(save_fn, index=False)

        return results_df, pvals_corrected

    def wilcoxon_test(
        self,
        correction_method: str = "fdr_bh",
        apply_correction: bool = True,
        p_formatter: bool = True,
        save: bool = False,
    ):
        # Load your dataset
        df = self.get_clean_data_landscapes(type="long")

        # Pivot to wide format: one row per ID + landscape, columns for wind and pv
        pivoted = df.pivot_table(
            index=["ID", "landscapes", "region"], columns="energy", values="values"
        ).reset_index()

        # Store results
        results = []

        # Loop through landscapes
        for landscape in self.valid_ls_survey:
            subset = pivoted[pivoted["landscapes"] == landscape].dropna(
                subset=["wind", "pv"]
            )

            diff = subset["wind"] - subset["pv"]
            diff_nonzero = diff[diff != 0]  # Wilcoxon ignores zero-differences
            n = len(diff_nonzero)
            if n == 0:
                continue

            try:
                stat, p = wilcoxon(subset["wind"], subset["pv"])

                # Compute z-score manually
                mean = n * (n + 1) / 4
                std = np.sqrt(n * (n + 1) * (2 * n + 1) / 24)
                z = (stat - mean) / std

                # Effect size
                r = z / np.sqrt(n)

                # Calculate 95% CI for effect size (r)
                ci_lower = r - 1.96 * (1 / np.sqrt(n))
                ci_upper = r + 1.96 * (1 / np.sqrt(n))

            except Exception:
                stat, p, z, r, ci_lower, ci_upper = (
                    np.nan,
                    np.nan,
                    np.nan,
                    np.nan,
                    np.nan,
                    np.nan,
                )

            results.append((landscape, stat, p, z, r, ci_lower, ci_upper, n))

        # Unpack and correct p-values
        landscapes, stats, pvals, zscores, effect_sizes, ci_lowers, ci_uppers, ns = zip(
            *results
        )

        if apply_correction:
            reject, pvals_corrected, _, alphacBonf = multipletests(
                pvals,
                alpha=0.05,
                method=correction_method,
                is_sorted=False,
            )
        else:
            pvals_corrected = pvals

        ci_formatted = [
            (
                f"[{round(max(-1, cil), 3)}, {round(min(1, cih), 3)}]"
                if not (np.isnan(cil) or np.isnan(cih))
                else np.nan
            )
            for cil, cih in zip(ci_lowers, ci_uppers)
        ]

        # Create DataFrame
        results_df = pd.DataFrame(
            {
                "landscape service": landscapes,
                "region": self.region,
                "n": ns,
                "statistic": [
                    f"{int(stat)}" if not np.isnan(stat) else np.nan for stat in stats
                ],
                "z score": [
                    round(z, 3) if not np.isnan(z) else np.nan for z in zscores
                ],
                "effect size (r)": [
                    round(r, 3) if not np.isnan(r) else np.nan for r in effect_sizes
                ],
                "95% CI": ci_formatted,
                "p value": pvals_corrected,
            }
        )

        if p_formatter:
            results_df["p value"] = results_df["p value"].apply(self.format_p)

        if save:
            results_df.to_excel(
                f"{self.outpaths['excel']}statistic_tests/{self.region}_wilcoxon_results_energy_pairwise.xlsx",
                index=False,
            )

        return results_df, pvals_corrected

    def friedman_test(
        self,
        energy: str,
        correction_method: str = "fdr_bh",
        apply_correction: bool = True,
        save: bool = False,
    ):
        # Temporarily enable LaTeX rendering for this plot
        rcParams["text.usetex"] = True  # Turn on LaTeX rendering

        rcParams["font.family"] = (
            "sans-serif"  # Font family (e.g., 'serif', 'sans-serif')
        )
        rcParams["font.serif"] = ["DejaVu Sans"]  # Specific sans font

        df = self.get_clean_data_landscapes("long")

        # Filter for one region and one energy type
        subset = df[(df["region"] == self.region) & (df["energy"] == energy)]

        # Pivot: rows = ID, columns = landscape, values = ratings
        pivoted = subset.pivot_table(index="ID", columns="landscapes", values="values")

        # Drop rows with any missing values
        pivoted = pivoted.dropna()

        # run Friedman test
        stat, p = friedmanchisquare(*[pivoted[col] for col in pivoted.columns])

        print(f"Group tested: {self.region}, {energy}")
        print(f"Friedman statistic = {stat:.3f}, p = {self.format_p(p)}")

        if p < 0.05:
            print("\nPerforming pairwise Wilcoxon tests:")
            pairs = list(itertools.combinations(pivoted.columns, 2))

            # Store p-values for correction
            p_values = []
            pairwise_results = {}
            pairwise_results_df = []

            for pair in pairs:
                # Get the data for the pair of landscapes
                data1 = pivoted[pair[0]]
                data2 = pivoted[pair[1]]

                # Perform the Wilcoxon test
                stat, p = wilcoxon(data1, data2)

                # Compute effect size r
                diff = data1 - data2
                diff_nonzero = diff[diff != 0]  # Wilcoxon ignores zero-differences
                n = len(diff_nonzero)
                if n == 0:
                    continue

                mean_rank = n * (n + 1) / 4
                std_rank = np.sqrt(n * (n + 1) * (2 * n + 1) / 24)
                z = (stat - mean_rank) / std_rank
                r = z / np.sqrt(n)

                # Compute CI for r (normal approx)
                se_r = 1 / np.sqrt(n)
                ci_lower = r - 1.96 * se_r
                ci_upper = r + 1.96 * se_r

                # Store p-value
                p_values.append(p)

                # Store the results for the heatmap (pair: p-value)
                pairwise_results[pair] = p

                # Store the results
                pairwise_results_df.append(
                    {
                        "Region": self.region,
                        "Energy": energy,
                        "Pair 1": pair[0],
                        "Pair 2": pair[1],
                        "n": n,
                        "W-statistic": int(stat),
                        "z-score": round(z, 3),
                        "Effect size (r)": round(r, 3),
                        "95% CI": f"[{round(max(-1, ci_lower), 3)}, {round(min(1, ci_upper), 3)}]",
                        "p value": None,  # Filled after correction
                    }
                )

                # Print the uncorrected result
                print(f"Wilcoxon test between {pair[0]} and {pair[1]}:")
                print(f" n = {n}, Statistic = {stat:.3f}, p = {self.format_p(p)}")

            # Apply Benjamini-Hochberg correction if needed
            if apply_correction:
                print("\nApplying Benjamini-Hochberg correction:")
                reject, corrected_p_values, _, _ = multipletests(
                    p_values, method=correction_method
                )

                # Update the results with corrected p-values
                for idx, pair in enumerate(pairs):
                    corrected_p = corrected_p_values[idx]
                    pairwise_results[pair] = corrected_p
                    print(
                        f"  {pair[0]} vs {pair[1]}: corrected p = {self.format_p(corrected_p)}"
                    )

                    # Indicate whether the null hypothesis is rejected
                    if reject[idx]:
                        print("  Result is significant after correction.")
                    else:
                        print("  Result is not significant after correction.")

                # Update results with corrected p-values
                for i, result in enumerate(pairwise_results_df):
                    corrected_p = corrected_p_values[i]
                    result["p value"] = self.format_p(corrected_p)

                # Create a DataFrame from the results
                results_df = pd.DataFrame(pairwise_results_df)

            # Now create the heatmap matrix for the pairwise corrected p-values
            landscapes = pivoted.columns

            heatmap_matrix = np.full((len(landscapes), len(landscapes)), np.nan)

            for i, landscape1 in enumerate(landscapes):
                for j, landscape2 in enumerate(landscapes):
                    if (
                        i < j
                    ):  # We only need to fill half of the matrix (upper triangle)
                        pair = (landscape1, landscape2)
                        corrected_p = pairwise_results.get(pair, np.nan)
                        heatmap_matrix[i, j] = corrected_p
                        heatmap_matrix[j, i] = corrected_p  # Symmetric matrix

            # Your thresholds and colors
            bounds = [0, 0.001, 0.01, 0.05, 1.0]  # thresholds for significant p values
            colors = [
                "#1f78b4",
                "#6baed6",
                "#a6cee3",
                "#d3d3d3",
            ]  # gradient colors (dark blue → light blue → gray)
            labels = ["***", "**", "*", "ns"]

            # Define a discrete colormap (you can adjust colors)
            cmap = mcolors.ListedColormap(colors)
            norm = mcolors.BoundaryNorm(bounds, cmap.N)

            # Create a mask for the lower triangle
            mask = np.triu(np.ones_like(heatmap_matrix, dtype=bool))

            # Create custom formatter for colorbar
            def clean_format(x, pos=None):
                """Format numbers without trailing zeros"""
                return f"{x:.3f}".lstrip("0").rstrip("0").rstrip(".") if x != 0 else "0"

            # Format values: remove leading zero and replace < .001 with "< .001"
            annot_data = np.full_like(heatmap_matrix, "", dtype=object)
            for i in range(heatmap_matrix.shape[0]):
                for j in range(heatmap_matrix.shape[1]):
                    val = heatmap_matrix[i, j]
                    if not np.isnan(val):
                        if val < 0.001:
                            annot_data[i, j] = r"\textless{} .001"
                        else:
                            annot_data[i, j] = (
                                f"{val:.3f}".lstrip("0").rstrip("0").rstrip(".")
                            )
                    else:
                        annot_data[i, j] = ""

            # Create a heatmap
            plt.figure(figsize=(8, 6))
            sns.set_style("white")
            ax = sns.heatmap(
                heatmap_matrix,
                annot=annot_data,
                cmap=cmap,
                norm=norm,
                xticklabels=landscapes,
                yticklabels=landscapes,
                cbar_kws={
                    "label": "p value",
                    "ticks": bounds,
                    "format": ticker.FuncFormatter(clean_format),  # Clean formatting
                },
                fmt="",
                # vmin=0,
                # vmax=1,
                mask=mask,
            )

            # Get the colorbar
            colorbar = ax.collections[0].colorbar

            # Calculate positions for asterisks (middle of each segment)
            midpoints = [
                (bounds[i] + bounds[i + 1]) / 2 for i in range(len(bounds) - 1)
            ]

            # Add asterisks as right-side labels
            cbar_ax = colorbar.ax
            for midpoint, label in zip(midpoints, labels):
                cbar_ax.text(
                    1.25,
                    midpoint,
                    label,
                    ha="left",
                    va="center",
                    transform=cbar_ax.transData,
                )

            plt.title(
                f"Pairwise Wilcoxon Test - Corrected p-values ({self.region}, {energy})",
                pad=10,
            )

            excel_fp = f"{self.outpaths['excel']}statistic_tests/{self.region}_wilcoxon_results_landscapes_pairwise_{energy}.xlsx"
            plot_fp = f"{self.outpaths['charts']}heatmaps/{self.region}_heatmap_pairwise_wilcoxon_{energy}.png"
            self.check_existing_directory(excel_fp)
            self.check_existing_directory(plot_fp)

            if save:
                results_df.to_excel(excel_fp, index=False)
                plt.savefig(plot_fp, dpi=self.dpi, bbox_inches="tight")

            plt.show()

            # Turn off LaTeX rendering for the rest of the script
            rcParams["text.usetex"] = False  # Turn off LaTeX rendering

            return results_df

    def shapiro_test(self) -> pd.DataFrame:
        results = []
        df = self.get_clean_data_landscapes("wide")
        print(df.columns)
        for col in df.columns:
            data = df[col]
            w, p_value = shapiro(data, nan_policy="omit")
            results.append(
                {
                    "test": "Shapiro-Wilk",
                    "landscape": col,
                    "region": self.short,
                    "w-statistic": w,
                    "p-value": p_value.round(4),
                }
            )

        return pd.DataFrame(results)

    def boxplot_landscapes(
        self,
        energy: str,
        correction_method: str,
        fig_nr: int = 1,
        language: str = "en",
        save: bool = False,
        plot_type: str = "single",
        input_data: str = "region",
        custom_inputs: bool = True,
        apply_correction: bool = True,
        verbose: int = 0,
        plot_title: bool = False,
    ) -> None:
        self.set_language(language)
        # Determine the other region based on self.short
        other_region = lauspree if self.short == "ingo" else ingo

        # Boxplot customization options
        boxprops = dict(color="black", linewidth=1)
        whiskerprops = dict(color="black", linestyle="--", linewidth=1)
        capprops = dict(color="black", linewidth=1)
        medianprops = dict(color="black", linewidth=1)
        flierprops = dict(marker="o", color="black", markersize=6, alpha=0.8)
        meanprops = dict(
            marker="d",
            markeredgecolor="#A9A9A9",
            markerfacecolor="#A9A9A9",
            markersize=6,
        )
        patch_artist = False

        # define correct landscape order(RES moved to before TIF)
        landscapes_order = self.valid_ls_survey

        if plot_type == "single":
            # Fetch data for both regions
            data = {
                self.region: self.get_clean_data_landscapes(type="wide"),
                other_region.region: other_region.get_clean_data_landscapes(
                    type="wide"
                ),
            }

            # Initialize plot
            fig, axes = plt.subplots(2, 2, figsize=(12, 6), sharex=False, sharey=True)

            # Adjust spacing between rows
            plt.subplots_adjust(hspace=5)

            # Letter enumeration for titles
            titles = iter(string.ascii_uppercase)
            title_pad = 6
            fontsize = 12
            tick_fontsize = 10

            # Iterate over the data and plot
            for i, (region_name, df) in enumerate(data.items()):
                # Separate into wind and PV data
                df_wind = df.loc[:, df.columns.str.startswith("W")]
                df_pv = df.loc[:, df.columns.str.startswith("PV")]

                df_wind = df_wind.loc[:, self.wind_order_questions_ls]
                df_pv = df_pv.loc[:, self.pv_order_questions_ls]

                # Plot wind data
                axes[i, 0].boxplot(
                    df_wind.dropna().values,
                    tick_labels=self.valid_ls_survey,
                    patch_artist=patch_artist,
                    boxprops=boxprops,
                    whiskerprops=whiskerprops,
                    capprops=capprops,
                    medianprops=medianprops,
                    flierprops=flierprops,
                    showmeans=True,
                    meanline=False,
                    meanprops=meanprops,
                )

                # Turn off the grid
                axes[i, 0].grid(False)

                # Ensure spines are visible
                for spine in axes[i, 0].spines.values():
                    spine.set_visible(True)
                    spine.set_edgecolor("black")

                axes[i, 0].set_title(
                    rf"$\mathbf{{{next(titles)}\ }}$" + f"{region_name} - Wind",
                    pad=title_pad,
                    fontsize=fontsize,
                    loc="left",
                    color="black",
                )
                axes[i, 0].tick_params(
                    axis="x", labelsize=tick_fontsize, direction="in"
                )
                axes[i, 0].tick_params(
                    axis="y", labelsize=tick_fontsize, direction="in"
                )
                axes[i, 0].set_ylabel(
                    self.translations[self.language]["boxplot"]["ylabel"],
                    fontsize=tick_fontsize,
                    color="black",
                )

                # Plot PV data
                axes[i, 1].boxplot(
                    df_pv.dropna().values,
                    tick_labels=self.valid_ls_survey,
                    patch_artist=patch_artist,
                    boxprops=boxprops,
                    whiskerprops=whiskerprops,
                    capprops=capprops,
                    medianprops=medianprops,
                    flierprops=flierprops,
                    showmeans=True,
                    meanline=False,
                    meanprops=meanprops,
                )
                # Turn off the grid
                axes[i, 1].grid(False)

                # Ensure spines are visible
                for spine in axes[i, 1].spines.values():
                    spine.set_visible(True)
                    spine.set_edgecolor("black")

                axes[i, 1].set_title(
                    rf"$\mathbf{{{next(titles)}\ }}$" + f"{region_name} - PV",
                    pad=title_pad,
                    fontsize=fontsize,
                    loc="left",
                    color="black",
                )
                axes[i, 1].tick_params(
                    axis="x", labelsize=tick_fontsize, direction="in"
                )
                axes[i, 1].tick_params(
                    axis="y", labelsize=tick_fontsize, direction="in"
                )

                axes[i, 0].tick_params(
                    axis="x", length=0
                )  # Remove x-tick marks from the first subplot
                axes[i, 1].tick_params(
                    axis="x", length=0
                )  # Remove x-tick marks from the second subplot

                # Ensure the x-tick labels are not bold
                for ax in axes.flat:
                    for label in ax.get_xticklabels():
                        label.set_fontweight("normal")

            # fig.suptitle(
            #     f"{self.translations[self.language]["figure"]["fig_title"]} {str(fig_nr)}",
            #     x=0.00,
            #     y=0.98,
            #     ha="left",
            #     fontsize=12,
            #     weight="bold",
            # )

            # Adjust layout
            plt.tight_layout()

            save_fn = f"X:/SmartArea/python/plots/charts/boxplot/boxplot_landscapes_region_single_{language}.png"
            self.check_existing_directory(save_fn)
            if save:
                plt.savefig(save_fn, dpi=self.dpi, bbox_inches="tight")
            plt.show()

        if plot_type == "grouped":
            # Temporarily enable LaTeX rendering for this plot
            rcParams["text.usetex"] = True  # Turn on LaTeX rendering

            rcParams["font.family"] = (
                "sans-serif"  # Font family (e.g., 'serif', 'sans-serif')
            )
            rcParams["font.serif"] = ["DejaVu Sans"]  # Specific sans font

            title_pad = 6
            fontsize = 14
            tick_fontsize = 12

            if input_data == "region":
                combined_df = pd.concat(
                    [
                        self.get_clean_data_landscapes(type="long"),
                        other_region.get_clean_data_landscapes(type="long"),
                    ],
                    ignore_index=True,
                )

                # Filter for specific energy data
                data = combined_df[combined_df["energy"] == energy].dropna(
                    subset=["values"]
                )

                # define pairs for statistical tests
                pairs = {
                    "pair1": self.region,
                    "pair2": other_region.region,
                }
            if input_data == "cluster":
                data = self.reshape_cluster_to_long()
                data = data[data["energy"] == energy].dropna(subset=["values"])

                # define pairs for statistical tests
                pairs = {
                    "pair1": 0,
                    "pair2": 1,
                }

            # set figure size
            plt.figure(figsize=(12, 6))

            ax = sns.boxplot(
                x="landscapes",
                y="values",
                hue=input_data,
                data=data,
                palette="Paired" if input_data == "region" else "Pastel2",
                showmeans=True,
                fliersize=5,
                whis=1.5,
                saturation=0.75,
                dodge=True,
                gap=0.2,
                linecolor="black",
                linewidth=1,
                whiskerprops=whiskerprops,
                capprops=capprops,
                flierprops=flierprops,
                medianprops=medianprops,
                meanprops=meanprops,
                order=landscapes_order,
            )

            # set y and x labels
            plt.ylabel(
                self.translations[self.language]["boxplot"]["ylabel"],
                fontsize=tick_fontsize,
                color="black",
            )
            plt.xlabel("")

            # Set tick label font sizes
            plt.xticks(fontsize=tick_fontsize, color="black")
            plt.yticks(fontsize=tick_fontsize, color="black")

            # Set frame color to black
            ax = plt.gca()  # Get the current axis
            for spine in ax.spines.values():
                spine.set_edgecolor("black")  # Set frame color to black

            # turn off the grid
            plt.grid(False)

            # Add annotations on the y-axis
            plt.annotate(
                self.translations[self.language]["boxplot"]["low"],  # Text to display
                xy=(0, 0),  # Position of the annotation (x, y)
                xytext=(-55, -18),  # Offset for the text
                textcoords="offset points",  # Use offset points for positioning
                fontsize=tick_fontsize,  # Font size
                color="black",  # Text color
                ha="right",  # Horizontal alignment
                va="center",  # Vertical alignment
            )

            plt.annotate(
                self.translations[self.language]["boxplot"]["high"],  # Text to display
                xy=(0, 100),  # Position of the annotation (x, y)
                xytext=(-55, 40),  # Offset for the text
                textcoords="offset points",  # Use offset points for positioning
                fontsize=tick_fontsize,  # Font size
                color="black",  # Text color
                ha="right",  # Horizontal alignment
                va="center",  # Vertical alignment
            )

            # Define groups for landscape services
            landscape_groups = {
                self.translations[self.language]["boxplot"]["ALQ"]: ["RTL", "LAS"],
                self.translations[self.language]["boxplot"]["SELQ"]: [
                    "AGR",
                    "FOR",
                    "RAW",
                    "RES",
                    "TIF",
                    "HIS",
                ],
                self.translations[self.language]["boxplot"]["ELQ"]: [
                    "ECO",
                    "PRO",
                    "WAT",
                ],
            }

            # Get the current axis
            ax = plt.gca()

            # Add a single label for each group
            for group, landscapes in landscape_groups.items():
                # Get the x-tick positions for the landscapes in this group
                xticks = [
                    xtick
                    for xtick, label in zip(ax.get_xticks(), ax.get_xticklabels())
                    if label.get_text() in landscapes
                ]
                if xticks:
                    # Calculate the midpoint of the x-tick positions
                    midpoint = sum(xticks) / len(xticks)
                    # Add the group label at the midpoint
                    ax.text(
                        midpoint,  # x-coordinate (midpoint of the group)
                        -0.225,  # y-coordinate (below the x-axis, adjust as needed)
                        group,  # Text to display
                        fontsize=12,  # Font size
                        color="black",  # Text color
                        ha="center",  # Horizontal alignment
                        va="top",  # Vertical alignment
                        transform=ax.get_xaxis_transform(),  # Transform to align with x-axis
                    )

            # Add vertical lines to divide the groups
            group_boundaries = []
            for landscapes in landscape_groups.values():
                # Get the last x-tick position of each group
                xticks = [
                    xtick
                    for xtick, label in zip(ax.get_xticks(), ax.get_xticklabels())
                    if label.get_text() in landscapes
                ]
                if xticks:
                    group_boundaries.append(max(xticks))

            # Draw vertical lines at the boundaries
            for boundary in group_boundaries[:-1]:  # Exclude the last boundary
                ax.axvline(
                    x=boundary + 0.5,  # Add 0.5 to place the line between groups
                    ymax=0,
                    ymin=-0.169,  # length of line below plot
                    color="black",  # Line color
                    linewidth=1,  # Line width
                    clip_on=False,  # extend line outwards of plot and dont clip it
                )

            # Adjust layout to make space for group labels
            plt.subplots_adjust(bottom=0.3)

            # define pairs for statistical comparison and adding significance indicators in the plot
            pairs_to_compare = [
                (("RTL", pairs["pair1"]), ("RTL", pairs["pair2"])),
                (("LAS", pairs["pair1"]), ("LAS", pairs["pair2"])),
                (("AGR", pairs["pair1"]), ("AGR", pairs["pair2"])),
                (("FOR", pairs["pair1"]), ("FOR", pairs["pair2"])),
                (("RAW", pairs["pair1"]), ("RAW", pairs["pair2"])),
                (("RES", pairs["pair1"]), ("RES", pairs["pair2"])),
                (("TIF", pairs["pair1"]), ("TIF", pairs["pair2"])),
                (("HIS", pairs["pair1"]), ("HIS", pairs["pair2"])),
                (("ECO", pairs["pair1"]), ("ECO", pairs["pair2"])),
                (("PRO", pairs["pair1"]), ("PRO", pairs["pair2"])),
                (("WAT", pairs["pair1"]), ("WAT", pairs["pair2"])),
            ]

            if custom_inputs:
                _, pvals = self.mann_whitney_u_test(
                    energy, input_data, correction_method=correction_method
                )
                annot = Annotator(
                    ax,
                    pairs_to_compare,
                    data=data,
                    x="landscapes",
                    y="values",
                    hue=input_data,
                    order=self.valid_ls_survey,
                )
                annot.configure(
                    verbose=verbose,
                    pvalue_thresholds=[
                        [0.001, "***"],
                        [0.01, "**"],
                        [0.05, "*"],
                        [1, "ns"],
                    ],
                )
                annot.set_pvalues(pvalues=pvals)
                annot.annotate()
            else:

                annot = Annotator(
                    ax,
                    pairs_to_compare,
                    data=data,
                    x="landscapes",
                    y="values",
                    hue=input_data,
                    order=self.valid_ls_survey,
                )
                annot.configure(
                    test="Mann-Whitney",
                    comparisons_correction=(
                        correction_method if apply_correction else None
                    ),
                    correction_format="replace",
                    text_format="star",
                    loc="inside",
                    verbose=verbose,
                    pvalue_thresholds=[
                        [0.001, "***"],
                        [0.01, "**"],
                        [0.05, "*"],
                        [1, "ns"],
                    ],
                )
                _, test_results = annot.apply_and_annotate()

                # pvals = [result.data.pvalue for result in test_results]

            # Re-order pivot_counts according to actual x-axis labels in the plot
            tick_labels = [tick.get_text() for tick in ax.get_xticklabels()]

            # Recreate the x_labels in the correct order
            x_labels = []
            for landscape in tick_labels:
                data_grouped1 = (
                    data[
                        (data[input_data] == pairs["pair1"])
                        & (data["energy"] == energy)
                    ]
                    .groupby(["landscapes", "energy"])["values"]
                    .agg(["count"])
                    .reset_index()
                )
                count1 = data_grouped1[data_grouped1["landscapes"] == landscape][
                    "count"
                ].values[0]
                data_grouped2 = (
                    data[
                        (data[input_data] == pairs["pair2"])
                        & (data["energy"] == energy)
                    ]
                    .groupby(["landscapes", "energy"])["values"]
                    .agg(["count"])
                    .reset_index()
                )
                count2 = data_grouped2[data_grouped2["landscapes"] == landscape][
                    "count"
                ].values[0]

                label = (
                    f"{landscape}\n"
                    r"\fontsize{10}{10}\selectfont $n_1 = " + str(count1) + r"$"
                    f"\n"
                    r"\fontsize{10}{10}\selectfont $n_2 = " + str(count2) + r"$"
                )
                x_labels.append(label)

            # Set the labels in the order of the current x-ticks
            ax.set_xticklabels(
                x_labels, rotation=0, ha="center", fontsize=tick_fontsize
            )

            # Calculate sample sizes for the legend
            legend_sample_sizes = data.groupby(input_data)["ID"].nunique()

            # Get handles and labels from the plot
            handles, labels = ax.get_legend_handles_labels()

            # Filter out the "mean" marker
            filtered = [(h, l) for h, l in zip(handles, labels) if l.lower() != "mean"]

            # Get sample sizes by matching labels (case-insensitive if nötig)
            legend_labels = []
            final_handles = []

            cluster_names = {
                0: self.translations[self.language]["boxplot"]["Cluster 0"],
                1: self.translations[self.language]["boxplot"]["Cluster 1"],
            }
            # Initialize a counter for ascending subscript numbers
            subscript_counter = 1

            for handle, label in filtered:
                label = int(label) if input_data == "cluster" else label
                try:
                    size = legend_sample_sizes[label]
                except KeyError:
                    # Try case-insensitive fallback
                    matching_label = next(
                        (idx for idx in legend_sample_sizes.index if idx == label),
                        None,
                    )
                    if matching_label:
                        size = legend_sample_sizes[matching_label]
                    else:
                        size = "?"
                legend_labels.append(
                    rf"{label} (N$_{{{subscript_counter}}}$ = {size})"
                    if input_data == "region"
                    else f"{cluster_names[label]} (N$_{{{subscript_counter}}}$ = {size})"
                )

                # Increment the counter
                subscript_counter += 1

                final_handles.append(handle)

            # Add the legend to the top-left corner
            plt.legend(
                handles=final_handles,
                labels=legend_labels,
                loc="upper left",  # Position the legend in the top-left corner
                frameon=False,  # Remove the frame around the legend
                fontsize=12,  # Adjust font size if needed
                title=None,  # Remove the title
                ncols=2,
                bbox_to_anchor=(-0.015, 1.12),  # Adjust position relative to the figure
            )

            # Add annotations on the y-axis
            plt.text(
                s=(
                    rf"\textit{{{energy}}}"
                    if input_data == "region"
                    else rf"\textit{{{self.region}, {energy}}}"
                ),  # Text to display
                x=10.85,  # Position of the annotation (x, y)
                y=124.5,  # Position of the annotation (x, y)
                fontsize=tick_fontsize,  # Font size
                color="black",  # Text color
                ha="right",  # Horizontal alignment
                va="center",  # Vertical alignment
            )
            if plot_title:
                title_text = f"\n\nComparison of landscape service suitability ratings for {energy} energy between the two study regions across landscape quality dimensions"
                # Add the suptitle to the top-right of the plot, outside the box
                plt.suptitle(
                    t=rf"$\mathbf{{Figure\ {fig_nr}}}${title_text}",  # The text for the suptitle
                    ha="left",  # Align the text to the left
                    va="center",  # Align the text vertically to the top
                    x=0.08,  # Adjust the horizontal position (closer to the right edge)
                    y=1.03,  # Adjust the vertical position (above the plot area)
                    fontsize=12,  # Font size
                    style="italic",
                )
            save_fn = (
                f"{self.outpaths['charts']}boxplot/boxplot_{input_data}_{energy}_{language}.png"
                if input_data == "region"
                else f"{self.outpaths['charts']}boxplot/boxplot_{self.region}_{input_data}_{energy}_{language}.png"
            )
            self.check_existing_directory(save_fn)
            if save:
                plt.savefig(save_fn, dpi=self.dpi, bbox_inches="tight")

            plt.show()

            # Turn off LaTeX rendering for the rest of the script
            rcParams["text.usetex"] = False  # Turn off LaTeX rendering

    def create_statistics_table(
        self,
        input_data: str,
        title: bool = False,
        save: bool = False,
    ) -> None:
        # Fetch data for both regions
        if input_data == "region":
            other_region = lauspree if self.short == "ingo" else ingo
            data = {
                self.region: self.get_clean_data_landscapes("long"),
                other_region.region: other_region.get_clean_data_landscapes("long"),
            }
            group_names = list(data.keys())
            sizes = [self.samplesize, other_region.samplesize]

        if input_data == "cluster":
            df = self.reshape_cluster_to_long()
            data = {
                "Cluster 1": df[df["cluster"] == 0],
                "Cluster 2": df[df["cluster"] == 1],
            }
            group_names = list(data.keys())
            sizes = [
                int(self.assign_clustering_to_df().groupby(level=1).size()[0]),
                int(self.assign_clustering_to_df().groupby(level=1).size()[1]),
            ]

        stats_tables = []
        agg_list = ["count", "mean", "median", "std"]

        for group_name, df in data.items():
            df_grouped = df.groupby(["landscapes", "energy"])
            stats = df_grouped["values"].agg(agg_list).reset_index().round(1)
            stats_tables.append(stats)

        combined_table = pd.concat(stats_tables, axis=1, keys=group_names)
        # Drop columns with duplicate data
        combined_table = combined_table.loc[:, ~combined_table.T.duplicated()]
        # rename stats columns with region name
        combined_table.columns = [
            f"{key}_{col}" if col in agg_list else col
            for key, col in combined_table.columns
        ]
        # merge the results of mann-whitney-u test to table
        # Create separate DataFrames for wind and PV with test results (p value)
        df_wind, _ = self.mann_whitney_u_test(
            "wind", input_data, correction_method="fdr_bh"
        )
        df_pv, _ = self.mann_whitney_u_test(
            "pv", input_data, correction_method="fdr_bh"
        )

        # Combine using pd.concat
        df_pvals_combined = pd.concat([df_wind, df_pv], ignore_index=True)
        combined_table_plus_whitney = pd.merge(
            combined_table,
            df_pvals_combined,
            on=["landscapes", "energy"],
        )

        combined_table_plus_whitney = combined_table_plus_whitney.drop(
            columns=[
                col for col in combined_table_plus_whitney.columns if "pair" in col
            ]
        )

        landscape_def = ColDef(
            name="landscapes",
            title="Landscape\nservice",
            width=0.44,
            border="right",
            textprops={"ha": "left", "weight": "bold"},
        )
        whitney_def = [
            ColDef(name="U-statistic", group="Mann-Whitney-U Test", width=0.3),
            ColDef(
                name="p value",
                title=r"$\it{p}$ value",
                group="Mann-Whitney-U Test",
                width=0.3,
                formatter=self.format_p,
            ),
        ]

        # Split data by energy type
        wind_df = combined_table_plus_whitney[combined_table["energy"] == "wind"]
        wind_df = wind_df.drop(columns="energy")
        pv_df = combined_table_plus_whitney[combined_table["energy"] == "pv"]
        pv_df = pv_df.drop(columns="energy")
        energy_dfs = {"wind": wind_df, "pv": pv_df}

        for i, (energy, data) in enumerate(energy_dfs.items()):
            # Define readable name
            energy_name = "photovoltaic" if energy == "pv" else "wind"

            # Create ColDefs only for relevant columns in this energy
            column_definitions = [
                ColDef(
                    name=col,
                    title=("SD" if stat == "std" else stat.capitalize()),
                    group=f"{group} ({energy}, " + r"$\it{N}$" + f" = {size})",
                    width=0.33,
                )
                for col in data.columns
                for group, size in zip(group_names, sizes)
                for stat in agg_list
                if stat in col and group in col
            ]

            count_def = [
                ColDef(
                    name=f"{group_names[0]}_count",
                    title=r"$\it{n}$",
                    group=f"{group_names[0]} ({energy}, "
                    + r"$\it{N}$"
                    + f" = {sizes[0]})",
                    width=0.2,
                ),
                ColDef(
                    name=f"{group_names[1]}_count",
                    title=r"$\it{n}$",
                    group=f"{group_names[1]} ({energy}, "
                    + r"$\it{N}$"
                    + f" = {sizes[1]})",
                    width=0.2,
                ),
            ]

            column_definitions = [
                *column_definitions,
                landscape_def,
                *whitney_def,
                *count_def,
            ]
            landscapes_order = self.valid_ls_survey
            data["landscapes"] = pd.Categorical(
                data["landscapes"], categories=landscapes_order, ordered=True
            )
            data = data.sort_values(by="landscapes")
            excel_fn = (
                f"{self.outpaths['excel']}MWU_{input_data}_{energy}.xlsx"
                if input_data == "region"
                else f"{self.outpaths['excel']}{self.region}_MWU_{input_data}_{energy}.xlsx"
            )
            self.check_existing_directory(excel_fn)
            data.to_excel(excel_fn, index=False)
            fig, ax = plt.subplots(figsize=(10, 6))
            tab = Table(
                data,
                index_col="landscapes",
                textprops={"ha": "center", "fontsize": 9},
                row_dividers=False,
                footer_divider=True,
                column_definitions=column_definitions,
            )

            tab.columns[f"{group_names[0]}_count"].set_facecolor("#f0f0f0")
            tab.columns[f"{group_names[1]}_count"].set_facecolor("#f0f0f0")

            if energy == "pv":
                energy_name = "photovoltaic"
            if energy == "wind":
                energy_name = "wind"

            title_text = (
                f"Statistical comparison of landscape service suitability for {energy_name} energy between the regions of Ingolstadt and Lausitz-Spreewald using Mann–Whitney U tests"
                if input_data == "region"
                else f"Statistical comparison of landscape service suitability for {energy_name} energy between clusters in the {self.region} region using Mann–Whitney U tests"
            )

            # Wrap the title text to a specified width
            wrapped_title = "\n".join(
                textwrap.wrap(title_text, width=100)
            )  # Adjust width as needed

            plt.title(
                wrapped_title if title else None,
                loc="left",
                fontsize=11,
            )

            save_fn = f"X:/SmartArea/python/plots/tables/statistics_{energy}.png"
            self.check_existing_directory(save_fn)
            if save:
                plt.savefig(save_fn, dpi=self.dpi, bbox_inches="tight")

            plt.show()

    ###CLUSTER###

    def fill_missing_values(
        self,
        slice_name: str = "landscapes",
    ) -> np.ndarray:
        df_sliced = self.slice_data(slice_name)

        # only use numeric columns in input df
        X = df_sliced._get_numeric_data()

        # filling in missing values using the k-Nearest Neighbors approach
        imputer = KNNImputer(n_neighbors=2, weights="distance")

        return imputer.fit_transform(X)

    def pca_analysis(
        self,
        slice_name: str = "landscapes",
    ) -> np.ndarray:
        X = self.fill_missing_values(slice_name)
        pca = PCA(n_components=2, random_state=2)
        X_pca = pca.fit_transform(X)

        print(
            "Explained Variance Ratio: "
            + str(pca.explained_variance_ratio_.cumsum()[1])
        )
        return X_pca

    def dendrogram(
        self,
        slice_name: str = "landscapes",
        linkage: str = "ward",
    ) -> None:
        X = self.fill_missing_values(slice_name)

        if linkage not in self.valid_linkage_methods:
            raise ValueError(
                f"Invalid value for linkage: {linkage}.\n\n Expected one of {self.valid_linkage_methods}"
            )

        # plot dendrogram for best number of clusters
        fig, ax = plt.subplots(figsize=(6, 4))
        shc.dendrogram(shc.linkage(X, method=linkage), ax=ax)
        ax.set_title(
            f"Cluster dendrogram using {linkage} linkage for {self.region}", pad=15
        )
        ax.set_ylabel("Euclidean distance", labelpad=10)

        # Remove x-axis tick labels
        ax.tick_params(bottom=False, left=True, labelbottom=False)
        ax.spines[["top", "bottom", "left", "right"]].set_visible(False)

        plt.show()

    def clustering(
        self,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        threshold: int = 600,
        printer: bool = False,
    ) -> List[int]:
        X = self.fill_missing_values(slice_name)

        if linkage not in self.valid_linkage_methods:
            raise ValueError(
                f"Invalid value for linkage: {linkage}.\n\n Expected one of {self.valid_linkage_methods}"
            )

        # fit model with best number of k from dendrogram
        cluster = AgglomerativeClustering(
            n_clusters=None,
            metric="euclidean",
            linkage=linkage,
            distance_threshold=threshold,
        )  # adjust threshold based on the dendrogram plot
        cluster_model = cluster.fit_predict(X)
        cluster_labels = cluster_model.tolist()
        # swap list values for Lausitz-Spreewald so that order of cluster label values from 0 to 1 is correct
        if (
            self.short == "lauspree" and len(Counter(cluster_labels).keys()) <= 2
        ):  # only swap if number of clusters is <= 2
            cluster_labels = [1 if x == 0 else 0 for x in cluster_labels]

        if printer:
            print(
                f"Cluster labels for region {self.region}:\n{Counter(cluster_labels)}\n"
            )

        return cluster_labels

    def assign_clustering_to_df(
        self,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        printer: bool = False,
    ) -> pd.DataFrame:
        cluster_labels = self.clustering(slice_name, linkage)
        df_sliced_cluster = self.slice_data(slice_name)
        df_sliced_cluster = df_sliced_cluster.set_index(
            pd.Index(cluster_labels, name="cluster"), append=True
        )
        if printer:
            print(
                f"Number of clusters for region {self.region} = {1+np.amax(cluster_labels)}\n"
            )
            print(
                f"AgglomerativeClustering w/ {linkage} result for region {self.region}:\n{Counter(cluster_labels)}\n"
            )
            print(
                f"Updated dataframe with Cluster IDs for region {self.region}:\n{df_sliced_cluster}\n"
            )
        return df_sliced_cluster

    def reshape_cluster_to_long(self):
        df = self.assign_clustering_to_df()

        # Reset index to make Cluster a column
        df_reset = df.reset_index()

        # Identify wind and PV columns
        wind_cols = [col for col in df.columns if col.startswith("W")]
        pv_cols = [col for col in df.columns if col.startswith("PV")]

        # Melt wind columns
        wind_long = pd.melt(
            df_reset,
            id_vars=["ID", "cluster"],
            value_vars=wind_cols,
            var_name="landscapes",
            value_name="values",
        )
        wind_long["energy"] = "wind"

        # Melt PV columns
        pv_long = pd.melt(
            df_reset,
            id_vars=["ID", "cluster"],
            value_vars=pv_cols,
            var_name="landscapes",
            value_name="values",
        )
        pv_long["energy"] = "pv"

        # Combine both dataframes
        df_long = pd.concat([wind_long, pv_long], ignore_index=True)

        # Rename landscape names
        df_long["landscapes"] = df_long["landscapes"].map(self.codes_dict)

        # Sort values
        df_long = df_long.sort_values(["landscapes", "energy"]).reset_index(drop=True)

        return df_long

    def get_cluster_ids(
        self,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        printer: bool = False,
    ) -> Dict[int, str]:
        df_sliced_cluster = self.assign_clustering_to_df(slice_name, linkage)
        grouped_cluster = df_sliced_cluster.groupby(level=1)
        cluster_id_dict = {
            str(cluster_label): df.index.get_level_values(0).astype(str).tolist()
            for cluster_label, df in grouped_cluster
        }
        if printer:
            print(
                f"Cluster ID dictionary for region {self.region}:\n\n{cluster_id_dict}"
            )
        return cluster_id_dict

    def cluster_means(
        self,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        printer: bool = False,
    ) -> None:
        df_sliced_cluster = self.assign_clustering_to_df(slice_name, linkage)
        n_clusters = df_sliced_cluster.index.get_level_values(1).unique().tolist()

        self.qmeans = {}
        self.gmeans = {}
        self.wmeans = {}
        self.pvmeans = {}

        for cluster_id in n_clusters:
            cluster_df = df_sliced_cluster.xs(
                cluster_id, level=1, axis=0, drop_level=False
            )
            numeric_data = cluster_df.select_dtypes(include=[np.number])

            # Store means for questions
            self.qmeans[cluster_id] = numeric_data.mean(axis=0)

            # Grand mean
            self.gmeans[cluster_id] = self.qmeans[cluster_id].mean()

            # Wind and PV means
            self.wmeans[cluster_id] = numeric_data.filter(regex="^W").mean().mean()
            self.pvmeans[cluster_id] = numeric_data.filter(regex="^PV").mean().mean()
            if printer:
                print(
                    f"+++ Statistics for Cluster {cluster_id} in region {self.region} +++\n"
                )
                print(
                    f"Descriptive statistics for Cluster {cluster_id} in {self.region}:\n{numeric_data.describe()}\n"
                )
                print(
                    f"Question means for Cluster {cluster_id} in {self.region}:\n{self.qmeans[cluster_id]}\n"
                )
                print(
                    f"Grand mean for Cluster {cluster_id} in {self.region}:\n{self.gmeans[cluster_id]}\n"
                )
                print(
                    f"Wind grand mean for Cluster {cluster_id} in {self.region}:\n{self.wmeans[cluster_id]}\n"
                )
                print(
                    f"PV grand mean for Cluster {cluster_id} in {self.region}:\n{self.pvmeans[cluster_id]}\n"
                )
                print("----------------------------------------------------")
        return {
            "gmeans": self.gmeans,
            "wmeans": self.wmeans,
            "pvmeans": self.pvmeans,
        }

    def cluster_count_by_category(
        self,
        column: str,
        slice_name: str = "landscapes",
        linkage: str = "ward",
        printer: bool = False,
    ) -> None:
        df_sliced_cluster = self.assign_clustering_to_df(slice_name, linkage)
        n_clusters = df_sliced_cluster.index.get_level_values(1).unique().tolist()

        if column not in self.valid_columns:
            raise ValueError(
                f"Invalid value for 'column': {column}.\n\nExpected one of {self.valid_columns}"
            )

        for cluster_id in n_clusters:
            cluster_df = df_sliced_cluster.xs(
                cluster_id, level=1, axis=0, drop_level=False
            )

            cluster_value_count = cluster_df[column].value_counts()

            total_count = df_sliced_cluster[column].value_counts()

            share = cluster_value_count.divide(total_count)
            if printer:
                print(f"CLUSTER {cluster_id}\n")
                print(
                    f"Counts by column '{column}' for Cluster {cluster_id} in {self.region}:\n{cluster_value_count}\n"
                )
                print(
                    f"Share of counts by column '{column}' for Cluster {cluster_id} in {self.region}:\n{share}\n"
                )
                print("----------------------------------------------------")

    def cluster_plot(
        self,
        fig_nr: int = 1,
        other_region=None,
        language: str = "en",
        save: bool = False,
    ) -> None:
        label_set = "cluster_plot"
        self.set_language(language)
        other_region = lauspree if self.short == "ingo" else ingo
        self.cluster_means()
        other_region.cluster_means()

        clusters = {
            self.region: self.assign_clustering_to_df(),
            other_region.region: other_region.assign_clustering_to_df(),
        }
        cluster_count = {
            self.region: clusters[self.region].groupby(level=1).size(),
            other_region.region: clusters[other_region.region].groupby(level=1).size(),
        }
        data = {self.region: self.qmeans, other_region.region: other_region.qmeans}

        means = {
            self.region: self.cluster_means(),
            other_region.region: other_region.cluster_means(),
        }

        index_list = self.qmeans[0].index.tolist()
        wind_list = [k for k in index_list if "W" in k]
        palette = [
            self.color_wind if x in wind_list else self.color_pv
            for x in self.qmeans[0].index
        ]

        # Initialize plot
        fig, axes = plt.subplots(2, 2, figsize=(10, 6), sharex=False, sharey=True)

        # Adjust spacing between rows
        plt.subplots_adjust(hspace=0.2)

        # Letter enumeration for titles
        titles = iter(string.ascii_uppercase)

        for i, (region_name, df) in enumerate(
            data.items()
        ):  # Iterate over subplots with i = 0, 1
            for j, cluster in enumerate(
                [df[0], df[1]]
            ):  # Iterate over clusters for each region with j = 0, 1
                cluster = cluster.reindex(self.order_questions_ls)
                # count information for title
                n_counts = cluster_count[region_name][
                    j
                ]  # Adjust to use the correct cluster index
                # barplot
                axes[i, j].bar(
                    cluster.index,
                    cluster.values,
                    color=palette,
                    edgecolor="k",
                    width=0.7,
                    linewidth=0.5,
                    zorder=2,
                )

                # Add grid (only y-axis)
                axes[i, j].grid(
                    True, axis="y", linestyle="-", linewidth=1, alpha=0.7, zorder=-1
                )
                axes[i, j].grid(False, axis="x")  # Explicitly disable the x-axis grid

                # Remove frame
                axes[i, j].spines["top"].set_visible(False)
                axes[i, j].spines["right"].set_visible(False)
                axes[i, j].spines["left"].set_visible(False)
                axes[i, j].spines["bottom"].set_visible(False)

                # Set title for subplots
                axes[i, j].set_title(
                    rf"$\mathbf{{{next(titles)}\ }}$"
                    + f"{region_name} - Cluster {j+1}\n(n={n_counts})",
                    pad=15,
                    fontsize=self.fontsizes_cluster["title"],
                    loc="left",
                )

                # Make x tick labels vertical
                plt.sca(axes[i, j])
                plt.xticks(rotation=45, ha="right", va="top")

                # Set y-tick range and labels
                axes[i, 0].set_yticks(range(0, 120, 20))
                axes[i, 0].set_yticklabels(
                    range(0, 120, 20), size=self.fontsizes_cluster["yticks"]
                )
                axes[i, 0].set_ylim(0, 100)
                axes[i, 0].set_ylabel(
                    "\n".join(
                        wrap(
                            self.translations[self.language][label_set]["ylabel"],
                            40,
                        )
                    ),
                    size=self.fontsizes_cluster["ylabel"],
                    labelpad=5,
                )

                # Add the horizontal red line and text annotation
                gmean_line = axes[i, j].axhline(
                    y=means[region_name]["gmeans"][j], color="k", linestyle="-", lw=1.25
                )

                # Add the blue horizontal line for wind mean
                axes[i, j].hlines(
                    y=means[region_name]["wmeans"][j],
                    xmin=-0.5,
                    xmax=10.5,
                    colors="#E8441A",
                    linestyles="--",
                    lw=1.25,
                )

                # Add the orange horizontal line for pv mean
                axes[i, j].hlines(
                    y=means[region_name]["pvmeans"][j],
                    xmin=10.5,
                    xmax=21.5,
                    colors="#E8441A",
                    linestyles="-.",
                    lw=1.25,
                )

                # Set the x tick labels
                x_dict = getattr(self, "landscapes_cluster_labels_dict_codes")[language]
                axes[i, j].set_xticks(range(len(self.qmeans[0])))
                axes[i, j].set_xticklabels(
                    [x_dict.get(tick, "") for tick in range(len(self.qmeans[0]))],
                    rotation=45,
                    ha="right",
                    va="top",
                    fontsize=8,
                )

                # Create custom legend handles and labels
                blue_line_obj = Line2D(
                    [],
                    [],
                    color="#E8441A",
                    linestyle="--",
                    lw=1.25,
                    label=self.translations[self.language][label_set]["legend_2"],
                )
                yellow_line_obj = Line2D(
                    [],
                    [],
                    color="#E8441A",
                    linestyle="-.",
                    lw=1.25,
                    label=self.translations[self.language][label_set]["legend_3"],
                )
                wind_bar_obj = mpl.patches.Patch(
                    color=self.color_wind, lw=1, fill=True, label="Wind"
                )
                pv_bar_obj = mpl.patches.Patch(
                    color=self.color_pv, lw=1, fill=True, label="PV"
                )

                # Add the custom handles and labels to the legend
                handles, labels = axes[0, 0].get_legend_handles_labels()
                handles += [
                    wind_bar_obj,
                    pv_bar_obj,
                    gmean_line,
                    blue_line_obj,
                    yellow_line_obj,
                ]
                labels += [
                    "Wind",
                    "PV",
                    self.translations[self.language][label_set]["legend_1"],
                    self.translations[self.language][label_set]["legend_2"],
                    self.translations[self.language][label_set]["legend_3"],
                ]

                fig.legend(
                    handles=handles,
                    labels=labels,
                    loc="lower center",
                    bbox_to_anchor=(0.5, -0.05),
                    ncols=len(handles),
                    fontsize=self.fontsizes_cluster["legend"],
                    frameon=False,
                )

                # Remove x and y ticks
                axes[i, j].tick_params(axis="x", length=0)  # Hide x ticks
                axes[i, j].tick_params(axis="y", length=0)  # Hide y ticks

                # Set the x-tick labels with a consistent font size across all axes
                for ax in fig.axes:
                    ax.tick_params(
                        axis="x", labelsize=8
                    )  # Adjust label size as needed for consistency
        fig.suptitle(
            f"{self.translations[self.language]["figure"]["fig_title"]} {fig_nr}",
            x=0.025,
            y=0.95,
            ha="left",
            fontsize=self.fontsizes_cluster["suptitle"],
            weight="bold",
        )
        plt.tight_layout()

        save_fn = (
            f"X:/SmartArea/python/plots/charts/cluster/cluster_{self.language}.png"
        )
        self.check_existing_directory(save_fn)
        if save:
            plt.savefig(save_fn, dpi=self.dpi, bbox_inches="tight")
        plt.show()

    ###RASTER###

    def gis_means(
        self,
        group: str,
        slice_name: str = "landscapes",
        save: bool = False,
        printer: bool = False,
    ) -> pd.DataFrame:
        valid_groups = ["landscapes", "id"]
        if group not in valid_groups:
            raise ValueError(
                f"Invalid value for group: {group}.\n\nExpected one of {valid_groups}"
            )

        # melt the data and remap columns
        df_melted = self.melt_data(slice_name)
        df_melted[slice_name] = df_melted[slice_name].replace(
            self.gis_dict
        )  # re-map column names to short names (RTL, LAS...) for gis

        # drop attribute rows so only value rows are left
        columns_to_drop = [*self.attributes_dict.values()][1:]
        df_gis = df_melted.drop(columns_to_drop, axis=1)

        # group by columns
        groupby_cols = (
            ["ID", slice_name, "energy"] if group == "id" else [slice_name, "energy"]
        )

        # Calculate means of the grouped columns
        grouped_means = df_gis.groupby(groupby_cols).mean()

        # Drop 'ID' if group is 'landscapes'
        if group == "landscapes" and "ID" in grouped_means.columns:
            grouped_means = grouped_means.drop("ID", axis=1)

        if save:
            out_fn = self.outpaths["excel"]
            self.check_existing_directory(out_fn)
            grouped_means.to_excel(f"{out_fn}{self.short}_gis_means_{group}.xlsx")
        if printer:
            print(
                f"Mean suitability scores for landscapes by {group} in region {self.region}:\n{grouped_means}\n"
            )

        return grouped_means

    def rasterize(
        self,
        group: str,
        landscape_to_create: List[str] = None,
        energy_to_create: List[str] = None,
        id_to_create: List[str] = None,
        slice_name: str = "landscapes",
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        valid_groups = ["landscapes", "id"]
        if group not in valid_groups:
            raise ValueError(
                f"Invalid value for energy: {group}.\n\nExpected one of {valid_groups}"
            )

        start_time = time.perf_counter()
        grouped_means = self.gis_means(group, slice_name)
        id_list = (
            grouped_means.index.get_level_values("ID").unique().tolist()
            if grouped_means.index.nlevels == 3
            else []
        )

        if landscape_to_create and not set(landscape_to_create).issubset(
            self.valid_ls_survey
        ):
            invalid_rasters = [
                raster
                for raster in landscape_to_create
                if raster not in self.valid_ls_survey
            ]
            raise ValueError(
                f"Invalid raster(s): {', '.join(invalid_rasters)}. Valid rasters are: {', '.join(self.valid_ls_survey)}."
            )

        for landscape in self.valid_ls_survey:
            # If `landscape_to_create` is None, process all raster
            # Otherwise, process only the raster in `landscape_to_create`
            if landscape_to_create and landscape not in landscape_to_create:
                continue

            for energy in self.energy:
                if energy_to_create and energy not in energy_to_create:
                    continue
                for i in id_list if id_list else [None]:
                    if id_to_create and i not in id_to_create:
                        continue

                    print(
                        f"{landscape} {energy}: {grouped_means.xs(
                    (i, landscape, energy) if i else (landscape, energy)
                    ).iloc[0]}"
                    )

                    if i:
                        shape_fn = f"{self.outpaths['shape']}shape_id/{self.short}_ID{str(i)}_{energy}_{landscape}.shp"
                        save_fn = f"{self.outpaths['raster']}raster_id/single_value_raster/{self.short}_ID{str(i)}_{energy}_{landscape}.tif"
                        plot_title = f"Mean value for {landscape} and {energy} and ID{i} in {self.short}"

                    else:
                        shape_fn = f"{self.outpaths['shape']}shape_landscape/{self.short}_{energy}_{landscape}_mean.shp"
                        save_fn = f"{self.outpaths['raster']}raster_landscape/{self.short}_{energy}_{landscape}_mean.tif"
                        plot_title = (
                            f"Mean value for {landscape} and {energy} in {self.short}"
                        )

                    if not self.overwrite_check(
                        save_fn, silent, overwrite, overwrite_all
                    ):
                        with rio.open(save_fn) as src:
                            raster = src.read(1)
                        if plotter:
                            self.quick_plot("raster", raster, plot_title)
                        continue

                    # actually creating file from here
                    start_time = time.perf_counter()
                    self.create_ls(
                        shapes_to_create=[landscape],
                        save=True,
                        plotter=False,
                        silent=True,
                        overwrite=False,
                        overwrite_all=False,
                    )
                    gdf = gpd.read_file(f"{self.outpaths['ls']}{landscape}.shp")
                    if landscape == "TIF":
                        gdf = gdf[
                            ~gdf["AREA_CODE"].isin([2510, 2511, 2512, 2513, 2519])
                        ]
                    if gdf.crs != self.crs:
                        gdf = gdf.to_crs(self.crs)

                    if "val_mean" not in gdf.columns:  # check if field exists
                        gdf["val_mean"] = None  # initialize field, float, two decimals
                        gdf["val_mean"] = gdf["val_mean"].astype("float64").round(2)

                    gdf["val_mean"] = grouped_means.xs(
                        (i, landscape, energy) if i else (landscape, energy)
                    ).iloc[0]

                    if save:
                        for out_fn in [shape_fn, save_fn]:
                            self.check_existing_directory(out_fn)
                        gdf.to_file(shape_fn, driver="ESRI Shapefile", mode="w")

                        aoi = gpd.read_file(
                            f"{self.filepaths['aoi']}"
                        )  # Load aoi shapefile for raster creating/saving
                        raster = self.create_raster(
                            gdf, "val_mean", save_fn, aoi, 100, self.crs
                        )
                    if plotter:
                        self.quick_plot("raster", raster, plot_title)
                    print(
                        f"Done! Created file {save_fn.split('/')[-1]} and {shape_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
                    )

        end_time = time.perf_counter()
        print(
            f"+++ rasterize for {group} in region {self.region} completed in {end_time - start_time:0.2f} seconds +++"
        )

    def raster_mean(
        self,
        group: str,
        energy_to_create: Union[str, List[str]] = None,
        id_to_create: Union[str, List[str]] = None,
        slice_name: str = "landscapes",
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> Dict[str, np.ndarray]:
        energy_to_create = self.convert_string_to_list(energy_to_create)
        id_to_create = self.convert_string_to_list(id_to_create)
        start_time = time.perf_counter()
        valid_groups = ["landscapes", "id"]
        if group not in valid_groups:
            raise ValueError(
                f"Invalid value for energy: {group}.\n\nExpected one of {valid_groups}"
            )

        rasters_output = {}

        if group == "landscapes":
            raster_dir = f"{self.outpaths['raster']}raster_landscape/*.tif"
            raster_pathlist = glob.glob(raster_dir)

            dict_processing_loop = {
                energy: [k for k in raster_pathlist if energy in k]
                for energy in self.energy
            }

            for energy, paths_list in dict_processing_loop.items():
                if energy_to_create and energy not in energy_to_create:
                    continue
                save_fn = f"{self.outpaths['raster']}raster_final/{self.short}_landscapes_{energy}_mean.tif"
                plot_title = f"Suitability map for {energy} in {self.short}"

                if not self.overwrite_check(save_fn, silent, overwrite, overwrite_all):
                    with rio.open(save_fn) as src:
                        raster = src.read(1)
                    if plotter:
                        self.quick_plot("raster", raster, plot_title, self.cmap_raster)
                    rasters_output[energy] = raster
                    continue

                # actually creating file from here
                start_time_loop = time.perf_counter()
                self.rasterize(
                    group=group,
                    save=True,
                    plotter=False,
                    silent=True,
                    overwrite=overwrite_all,
                    overwrite_all=overwrite_all,
                )
                check, missing = self.check_substring_list(
                    self.valid_ls_survey, paths_list
                )
                if not check:
                    self.rasterize(
                        group=group,
                        raster_to_create=missing,
                        energy_to_create=[energy],
                        save=True,
                        silent=True,
                        plotter=False,
                    )
                    paths_list = [k for k in glob.glob(raster_dir) if energy in k]

                rasters = [rio.open(path).read(1) for path in paths_list]

                out_mean = np.nanmean(rasters, axis=0)

                with rio.open(paths_list[0]) as src:
                    meta = src.meta.copy()

                if plotter:
                    self.quick_plot("raster", out_mean, plot_title, self.cmap_raster)
                if save:
                    self.check_existing_directory(save_fn)
                    with rio.open(save_fn, "w+", **meta) as dst:
                        dst.write(out_mean.astype(rio.float32), 1)

                end_time_loop = time.perf_counter()
                print(
                    f"file '{save_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n"
                )

                rasters_output[energy] = out_mean

        if group == "id":
            raster_dir = f"{self.outpaths['raster']}raster_id/single_value_raster/*.tif"
            raster_pathlist = glob.glob(raster_dir)
            id_list = [
                str(k)
                for k in self.df_survey.index.get_level_values("ID").unique().tolist()
            ]

            dict_processing_loop = {
                int(key): {
                    energy: [
                        k for k in raster_pathlist if energy in k and f"_ID{key}_" in k
                    ]
                    for energy in self.energy
                }
                for key in id_list
            }

            for i, energy_dict in dict_processing_loop.items():
                if id_to_create and str(i) not in id_to_create:
                    continue
                for energy, paths_list in energy_dict.items():
                    if energy_to_create and energy not in energy_to_create:
                        continue
                    save_fn = f"{self.outpaths['raster']}raster_id/{self.short}_ID{i}_{energy}_mean.tif"
                    plot_title = (
                        f"Suitability map for ID{i} and {energy} in {self.short}"
                    )

                    if not self.overwrite_check(
                        save_fn, silent, overwrite, overwrite_all
                    ):
                        with rio.open(save_fn) as src:
                            raster = src.read(1)
                        if plotter:
                            self.quick_plot(
                                "raster", raster, plot_title, self.cmap_raster
                            )
                        rasters_output[energy] = raster
                        continue

                    # actually creating file from here
                    start_time_loop = time.perf_counter()
                    paths_list = [
                        k for k in paths_list if energy in k and f"_ID{i}_" in k
                    ]
                    check, missing = self.check_substring_list(
                        self.valid_ls_survey, paths_list
                    )
                    if not check:
                        self.rasterize(
                            group=group,
                            landscape_to_create=missing,
                            energy_to_create=[energy],
                            id_to_create=[i],
                            save=True,
                            silent=True,
                            plotter=False,
                        )
                        paths_list = [
                            k
                            for k in glob.glob(raster_dir)
                            if energy in k and f"_ID{i}_" in k
                        ]

                    rasters = [
                        rio.open(path).read(1)
                        for path in paths_list
                        if energy in path and f"_ID{i}_" in path
                    ]

                    out_mean = np.nanmean(rasters, axis=0)

                    with rio.open(paths_list[0]) as src:
                        meta = src.meta.copy()
                    if plotter:
                        self.quick_plot(
                            "raster", out_mean, plot_title, self.cmap_raster
                        )
                    if save:
                        self.check_existing_directory(save_fn)
                        with rio.open(save_fn, "w+", **meta) as dst:
                            dst.write(out_mean.astype(rio.float32), 1)

                    end_time_loop = time.perf_counter()
                    print(
                        f"file '{save_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n"
                    )

                    rasters_output[energy] = out_mean

        return rasters_output

    def raster_mean_subset_by_id(
        self,
        data: str,
        column: str = None,
        linkage: str = "ward",
        subset_to_create: List[str] = None,
        energy_to_create: List[str] = None,
        slice_name: str = "landscapes",
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> None:
        valid_data = ["cluster", "columns"]
        if data not in valid_data:
            raise ValueError(
                f"Invalid value for 'data': {data}.\n\nExpected one of {valid_data}"
            )

        if data == "cluster":
            subsets = [*self.get_cluster_ids(slice_name, linkage).keys()]
            id_lists = [*self.get_cluster_ids(slice_name, linkage).values()]

        if data == "columns":
            valid_columns = {"field", "category"}
            if column not in valid_columns:
                raise ValueError(
                    f"Invalid value for 'column': {column}\n\nExpected one of {valid_columns}"
                )
            subsets = [*self.subset_id(column).keys()]
            id_lists = [*self.subset_id(column).values()]

        if subset_to_create and subset_to_create not in subsets:
            raise ValueError(
                f"Invalid value for 'subset_to_create': {subset_to_create}\n\nExpected one of {subsets}"
            )

        raster_dir = f"{self.outpaths['raster']}raster_id/*.tif"
        raster_pathlist = glob.glob(raster_dir)

        # creating a defaultdict for each subset with the following structure: {subset: default: []}, so it can be filled with energy and id lists in the next step
        dict_processing_loop = {subset: defaultdict(list) for subset in subsets}
        # filling the defaultdicts with data
        for subset in subsets:
            for energy in self.energy:
                for i in id_lists[subsets.index(subset)]:
                    dict_processing_loop[subset][energy].extend(
                        k for k in raster_pathlist if energy in k and f"_ID{i}_" in k
                    )

        for subset, energy_dict in dict_processing_loop.items():
            if subset_to_create and subset not in subset_to_create:
                continue
            for energy, paths_list in energy_dict.items():
                if energy_to_create and energy not in energy_to_create:
                    continue

                if data == "cluster":
                    save_fn = f"{self.outpaths['raster']}raster_cluster/{self.short}_cluster{subset}_{energy}_mean.tif"
                    plot_title = f"Suitability map for Cluster {int(subset)+1} and {energy} in {self.short}"
                if data == "columns":
                    save_fn = f"{self.outpaths['raster']}raster_subset/{column}/{self.short}_{subset}_{energy}_mean.tif"
                    plot_title = f"Suitability map for group {subset} and {energy} in {self.short}"

                if not self.overwrite_check(save_fn, silent, overwrite, overwrite_all):
                    with rio.open(save_fn) as src:
                        raster = src.read(1)
                    if plotter:
                        self.quick_plot("raster", raster, plot_title, self.cmap_raster)
                    continue

                # actually creating file from here
                start_time_loop = time.perf_counter()

                check_list = ["_ID" + k + "_" for k in id_lists[subsets.index(subset)]]
                check, missing = self.check_substring_list(check_list, paths_list)
                missing = [re.sub(r"_ID(\d+)_", r"\1", k) for k in missing]
                if not check:
                    self.raster_mean(
                        group="id",
                        energy_to_create=energy,
                        id_to_create=missing,
                        save=True,
                        plotter=False,
                        silent=True,
                        overwrite=overwrite,
                    )
                    paths_list = [
                        k
                        for k in glob.glob(raster_dir)
                        for i in id_lists[subsets.index(subset)]
                        if energy in k and f"_ID{i}_" in k
                    ]
                rasters = [
                    rio.open(path).read(1) for path in paths_list if energy in path
                ]

                out_mean = np.nanmean(rasters, axis=0)

                with rio.open(paths_list[0]) as src:
                    meta = src.meta.copy()
                if plotter:
                    self.quick_plot("raster", out_mean, plot_title, self.cmap_raster)
                if save:
                    self.check_existing_directory(save_fn)
                    with rio.open(save_fn, "w+", **meta) as dst:
                        dst.write(out_mean.astype(rio.float32), 1)

                end_time_loop = time.perf_counter()
                print(
                    f"file '{save_fn}' written to directory in {end_time_loop - start_time_loop:0.2f} seconds\n"
                )

    ###MAPS###

    def read_raster(
        self,
        energy: str,
        landscape: str = None,
        category: str = None,
        field: str = None,
        id_nr: int = None,
        cluster: int = None,
        agreement: str = None,
        match: bool = False,
        comparison: bool = False,
    ) -> Union[
        np.ndarray,
        Tuple[float, float, float, float],
        float,
        float,
    ]:
        if energy not in self.energy:
            raise ValueError(
                f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}"
            )

        # Ensure only one of category, field, id_number, or cluster is not None
        provided_args = [
            category,
            field,
            id_nr,
            cluster,
            agreement,
            match,
            comparison,
        ]
        if sum(arg is not None and arg is not False for arg in provided_args) > 1:
            raise ValueError(
                "At most one of landscape, category, field, id_number, cluster, or agreement must be provided."
            )

        if landscape is not None and landscape not in self.valid_ls_survey:
            raise ValueError(
                f"Invalid value for landscape: {landscape}.\n\nExpected one of {self.valid_ls_survey}"
            )
        if category is not None and category not in self.valid_categories:
            raise ValueError(
                f"Invalid value for category: {category}.\n\nExpected one of {self.valid_categories}"
            )
        if field is not None and field not in self.valid_fields:
            raise ValueError(
                f"Invalid value for field: {field}.\n\nExpected one of {self.valid_fields}"
            )
        if id_nr is not None and id_nr not in self.valid_ids:
            raise ValueError(
                f"Invalid value for id_number: {id_nr}.\n\nExpected one of {self.valid_ids}"
            )
        if cluster is not None and cluster not in self.valid_clusters:
            raise ValueError(
                f"Invalid value for cluster: {cluster}.\n\nExpected one of {self.valid_clusters}"
            )
        if agreement is not None and agreement not in self.valid_restrictions_plot:
            raise ValueError(
                f"Invalid value for agreement: {agreement}.\n\nExpected one of {self.valid_restrictions_plot}"
            )

        if landscape is not None:
            raster_path = f"{self.outpaths["raster"]}raster_landscape/{self.short}_{energy}_{landscape}_mean.tif"
        elif category is not None:
            raster_path = f"{self.outpaths["raster"]}raster_subset/category/{self.short}_{category}_{energy}_mean.tif"
        elif field is not None:
            raster_path = f"{self.outpaths["raster"]}raster_subset/field/{self.short}_{field}_{energy}_mean.tif"
        elif id_nr is not None:
            raster_path = f"{self.outpaths["raster"]}raster_id/{self.short}_ID{str(id_nr)}_{energy}_mean.tif"
        elif cluster is not None:
            raster_path = f"{self.outpaths["raster"]}raster_cluster/{self.short}_cluster{str(cluster)}_{energy}_mean.tif"
        elif agreement is not None:
            raster_path = f"{self.outpaths['restriction']}raster/raster_endprodukt/{self.short}_{energy}_{agreement}_agreement.tif"
        elif match:
            raster_path = f"{self.outpaths['restriction']}raster/raster_endprodukt/{self.short}_{energy}_match_categorical.tif"
        elif comparison:
            raster_path = f"{self.outpaths['restriction']}raster/raster_endprodukt/{self.short}_{energy}_comparison_categorical.tif"
        else:
            raster_path = f"{self.outpaths["raster"]}raster_final/{self.short}_landscapes_{energy}_mean.tif"

        with rio.open(raster_path) as src:
            self.raster = src.read(1)
            self.bounds = plotting_extent(src)
            self.maxval = np.nanmax(self.raster).astype(float)
            self.minval = np.nanmin(self.raster).astype(float)
            self.nodata = src.nodata

        return self.raster, self.bounds, self.maxval, self.minval, self.nodata

    def define_custom_colormap(
        self,
        energy: str,
    ):
        # Define the fixed color mapping
        with rio.open(
            f"{self.outpaths['restriction']}raster/raster_endprodukt/{self.short}_{energy}_comparison_categorical.tif"
        ) as src:
            encoded_raster = src.read(1)

        unique_values = np.unique(encoded_raster)
        unique_values = unique_values[
            unique_values != src.nodata
        ]  # remove nodata from list

        # Ensure values are sorted and mapped correctly
        sorted_values = sorted(unique_values)
        color_list = [self.category_colors[val] for val in sorted_values]
        custom_cmap = ListedColormap(color_list)
        # Add one more boundary than the number of unique values
        boundaries = np.append(sorted_values, sorted_values[-1] + 1)
        norm = BoundaryNorm(boundaries, custom_cmap.N, clip=True)
        ticks = sorted_values

        return custom_cmap, norm, ticks

    def plot_raster(
        self,
        energy: str,
        agreement: str = None,
        match: bool = False,
        comparison: bool = False,
    ) -> None:
        if agreement == "merged":
            cmap, norm = self.colormap_agreement(agreement)
        elif agreement == "exc":
            cmap, norm = self.colormap_agreement(agreement)
        elif agreement == "res":
            cmap, norm = self.colormap_agreement(agreement)
        elif agreement == "free":
            cmap, norm = self.colormap_agreement(agreement)
        elif match:
            cmap = ListedColormap(
                ["none", "red", "green"]
            )  # 0=Transparent, 1=Red, 2=Green
            norm = mpl.colors.Normalize(vmin=0, vmax=2)
        elif comparison:
            cmap, norm, ticks = self.define_custom_colormap(energy=energy)
        else:
            cmap = self.cmap_raster
            norm = mpl.colors.Normalize(vmin=0, vmax=100)

        # Mask nodata values
        masked_data = np.ma.masked_equal(self.raster, self.nodata)

        # plot the raster file as an image
        self.ax.imshow(
            masked_data,
            extent=self.bounds,  # use the bounds as extent for image plot
            cmap=cmap,  # apply colormap to raster
            norm=norm,  # apply norm to raster
        )

    def colorbar(
        self,
        energy: str,
        agreement: str = None,
        match: bool = False,
        comparison: bool = False,
    ) -> None:
        language = self.language
        if agreement == "merged":
            cmap, norm = self.colormap_agreement(agreement)
            ticks = [150, 250, 350]
            tick_labels = self.translations[language]["map_agreement_merged"][
                "tick_labels"
            ]
            label = self.translations[language]["map_general"]["colorbar_agreement"]
        elif agreement == "exc":
            cmap, norm = self.colormap_agreement(agreement)
            ticks = [0, 50, 100]
            tick_labels = self.translations[language]["map_agreement_exc"][
                "tick_labels"
            ]
            label = self.translations[language]["map_general"]["colorbar_agreement"]
        elif agreement == "res":
            cmap, norm = self.colormap_agreement(agreement)
            ticks = [0, 50, 100]
            tick_labels = self.translations[language]["map_agreement_res"][
                "tick_labels"
            ]
            label = self.translations[language]["map_general"]["colorbar_agreement"]
        elif agreement == "free":
            cmap, norm = self.colormap_agreement(agreement)
            ticks = [0, 50, 100]
            tick_labels = self.translations[language]["map_agreement_free"][
                "tick_labels"
            ]
            label = self.translations[language]["map_general"]["colorbar_agreement"]
        elif match:
            cmap = ListedColormap(["red", "green"])  # 0=Transparent, 1=Red, 2=Green
            norm = mpl.colors.Normalize(vmin=1, vmax=2)
            ticks = [1.25, 1.75]
            tick_labels = self.translations[language]["map_match"]["tick_labels"]
            label = ""
        elif comparison:
            cmap, norm, ticks = self.define_custom_colormap(energy=energy)
            tick_labels = ticks
            ticks = np.array(ticks)
            midpoints = (ticks[:-1] + ticks[1:]) / 2
            midpoints = np.append(midpoints, ticks[-1] + 0.5)
            ticks = midpoints
            label = self.translations[language]["map_comparison"]["colorbar_label"]
        else:
            cmap = self.cmap_raster
            vmin = 0
            vmax = 100
            ticks = [0, 20, 40, 60, 80, 100]
            tick_labels = [str(x) for x in ticks]
            norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)
            label = self.translations[self.language]["map_general"]["colorbar"]

        borderpad = -3
        pad = 10

        cbax = inset_axes(
            self.ax,
            width="100%",
            height="2.5%",
            loc="lower center",
            borderpad=borderpad,
        )

        self.cbar = self.fig.colorbar(
            mpl.cm.ScalarMappable(norm=norm, cmap=cmap),
            cax=cbax,
            orientation="horizontal",
            label=label,
        )

        # Manually set the tick positions
        self.cbar.set_ticks(ticks)
        self.cbar.set_ticklabels(tick_labels)

        # Add minor ticks at segment boundaries (example: 100, 200, 300, 400)
        if agreement == "merged":
            segment_ends = [100, 200, 300, 400]
            self.cbar.ax.tick_params(which="minor", length=5, width=1.5, color="black")
            self.cbar.set_ticks(segment_ends, minor=True)

        cbax.tick_params(
            which="major",
            labelsize=self.fontsizes_map["colorbar_ticks"],
            length=7,
            width=1,
        )
        cbax.tick_params(
            which="minor",
            labelsize=self.fontsizes_map["colorbar_ticks"],
            length=4,
            width=1,
        )

        self.cbar.set_label(
            label, fontsize=self.fontsizes_map["colorbar_label"], labelpad=pad
        )

        # Set the linewidth and color of the colorbar frame
        for spine in cbax.spines.values():
            spine.set_linewidth(1)  # Set the desired linewidth here
            spine.set_edgecolor("black")  # Set the desired edge color here

    def read_shape(
        self,
        energy: str,
        restriction: str,
        level: str,
    ) -> gpd.GeoDataFrame:
        if energy not in self.energy:
            raise ValueError(
                f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}"
            )
        if restriction not in self.valid_restrictions_plot:
            raise ValueError(
                f"Invalid value for restriction: {restriction}.\n\nExpected one of {self.valid_restrictions_plot}"
            )
        if level not in self.valid_levels:
            raise ValueError(
                f"Invalid value for level: {level}.\n\nExpected one of {self.valid_levels}"
            )
        self.shp = gpd.read_file(
            f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_{restriction}_{level}.shp"
        )
        return self.shp

    def plot_shape(self, restriction: str):
        if restriction == "free":
            color = "#09B054"
            handle = mpl.patches.Patch(
                color=color,
                lw=0,
                label=self.translations[self.language]["legend_restriction_single"][
                    restriction
                ],
            )
            self.handles.append(handle)
        elif restriction == "res":
            color = "#FDC000"
            handle = mpl.patches.Patch(
                color=color,
                lw=0,
                label=self.translations[self.language]["legend_restriction_single"][
                    restriction
                ],
            )
            self.handles.append(handle)
        elif restriction == "exc":
            color = "#C00505"
            handle = mpl.patches.Patch(
                color=color,
                lw=0,
                label=self.translations[self.language]["legend_restriction_single"][
                    restriction
                ],
            )
            self.handles.append(handle)
        else:
            color = self.shp["status"].map(self.cmap_shape)
            for keys, colors in self.cmap_shape.items():
                handle = mpl.patches.Patch(
                    color=colors,
                    lw=0,
                    label=self.translations[self.language]["legend_restriction"][keys],
                )
                self.handles.append(handle)

        self.shp.plot(
            ax=self.ax,
            lw=0,
            color=color,
        )

    def subplot(self) -> Union[mpl.figure.Figure, mpl.axes._axes.Axes]:
        self.fig, self.ax = plt.subplots(figsize=(10, 10))
        return self.fig, self.ax

    def plot_aoi(self) -> None:
        aoi = gpd.read_file(self.filepaths["aoi"])
        color = "black"
        lw = 1.5
        aoi.plot(color="none", lw=lw, edgecolor=color, ax=self.ax, zorder=5)
        handle = mpl.patches.Patch(
            color=color, lw=lw, fill=False, label=f"{self.region} region"
        )
        self.handles.append(handle)

    def plot_aoi_county(self) -> None:
        aoi = gpd.read_file(self.filepaths["aoi_county"])
        color = "black"
        lw = 1.5
        aoi.plot(color="none", lw=lw, edgecolor=color, ax=self.ax, zorder=5)
        handle = mpl.patches.Patch(
            color=color,
            lw=lw,
            fill=False,
            label=self.translations[self.language]["map_general"]["county"],
        )
        self.handles.append(handle)

    def plot_texc(self) -> None:
        texc = gpd.read_file(f"{self.outpaths["lq"]}EXC.shp")
        texc = texc.to_crs(self.crs)
        color = "grey"
        lw = 0
        alpha = 1
        texc.plot(color=color, lw=lw, alpha=alpha, ax=self.ax, zorder=4)
        handle = mpl.patches.Patch(
            color=color,
            lw=lw,
            fill=True,
            alpha=alpha,
            label=self.translations[self.language]["map_general"]["texc"],
        )
        self.handles.append(handle)

    def plot_wind_zones(self) -> None:
        wind = gpd.read_file(self.filepaths["wind_zones"])
        color = "#1B58E9"
        lw = 1.25
        hatch = "///"
        alpha = 1
        wind.plot(
            color="none",
            hatch=hatch,
            lw=lw,
            edgecolor=color,
            alpha=alpha,
            ax=self.ax,
            zorder=6,
        )
        handle = mpl.patches.Patch(
            color=color,
            hatch=hatch,
            lw=lw,
            fill=False,
            alpha=alpha,
            label=self.translations[self.language]["map_general"]["wind zones"],
        )
        self.handles.append(handle)

    def plot_wea(self) -> None:
        wea = gpd.read_file(self.filepaths["wea"])
        wea = wea.to_crs(self.crs)
        color = "red"
        ms = 0.95
        m = "o"
        alpha = 0.75
        lw = 1.25
        wea.plot(
            color=color,
            ax=self.ax,
            marker=m,
            markersize=ms,
            alpha=alpha,
            path_effects=[
                path_effects.Stroke(linewidth=lw, foreground="black"),
                path_effects.Normal(),
            ],
            zorder=12,
        )
        handle = mlines.Line2D(
            [],
            [],
            color=color,
            marker=m,
            linestyle="None",
            markersize=10,
            label=self.translations[self.language]["map_general"]["wea"],
        )
        self.handles.append(handle)

    def plot_cities(self) -> None:
        cities = gpd.read_file(self.filepaths["cities"])
        cities = cities.to_crs(self.crs)
        color = "black"
        lw = 3
        ms = 10
        cities.plot(
            color=color,
            ax=self.ax,
            markersize=ms,
            path_effects=[
                path_effects.Stroke(linewidth=lw, foreground="white"),
                path_effects.Normal(),
            ],
            zorder=7,
        )
        # get list of names and geometry for each point
        names = cities["name"].copy()
        geometries = cities["geometry"].copy()

        y_offset = 1000
        alpha = 0.8

        # plot labels for each point using their geometry
        for n, g in zip(names, geometries):
            xy = g.coords[0]
            self.ax.text(
                xy[0],
                (xy[1] + y_offset),
                n,
                ha="center",
                va="bottom",
                alpha=alpha,
                fontsize=self.fontsizes_map["city_labels"],
                path_effects=[
                    path_effects.Stroke(linewidth=lw, foreground="white"),
                    path_effects.Normal(),
                ],
                zorder=10,
            )

    def xy_labels_ticks(self) -> None:
        # remove y labels and ticks
        self.ax.set_ylabel("")
        self.ax.set_yticks([])
        self.ax.set_yticklabels([])

        # remove x labels and ticks
        self.ax.set_xlabel("")
        self.ax.set_xticks([])
        self.ax.set_xticklabels([])

    def north_arrow(self) -> None:
        # load a png image for the north arrow
        north_arrow_image = img.imread(self.fp_north_arrow)

        # create an inset axis based on the existing axis for placing the north arrow inside the plot
        if self.short == "lauspree":
            ax_north = inset_axes(
                self.ax,
                width="5%",
                height="5%",
                loc="lower right",
                bbox_to_anchor=(-0.055, 0.06, 1, 1),
                bbox_transform=self.ax.transAxes,
            )
        if self.short == "ingo":
            ax_north = inset_axes(
                self.ax,
                width="5%",
                height="5%",
                loc="upper right",
                bbox_to_anchor=(-0.055, 0.015, 1, 1),
                bbox_transform=self.ax.transAxes,
            )

        ax_north.imshow(north_arrow_image)  # plot north arrow image on inset ax
        ax_north.axis("off")  # turn off all axes and ticks etc. for north arrow

    def inset_map(self) -> None:
        # create an inset axis for placing an overwiew map inside the plot
        inset_map = inset_axes(
            self.ax,
            width="17.5%",
            height="17.5%",
            loc="upper left",
            bbox_to_anchor=(-0.0225, 0.015, 1, 1),
            bbox_transform=self.ax.transAxes,
        )

        ger_shp = gpd.read_file(self.fp_shape_ger)
        ger_shp.plot(color="none", linewidth=0.5, edgecolor="k", ax=inset_map)

        aoi_shp = gpd.read_file(self.filepaths["aoi"])
        aoi_shp = aoi_shp.to_crs(ger_shp.crs)
        aoi_shp.plot(facecolor="red", linewidth=0, ax=inset_map)

        inset_map.set_xticks([])
        inset_map.set_yticks([])

        # Set the linewidth and color of the inset frame
        for spine in inset_map.spines.values():
            spine.set_linewidth(1)  # Set the desired linewidth here
            spine.set_edgecolor("black")  # Set the desired color here

    def scalebar(self) -> None:
        # Create a FontProperties object with the desired fontsize
        font_properties = {"size": self.fontsizes_map["scalebar"]}

        # add a scalebar
        scalebar = ScaleBar(
            dx=1,
            location="lower right",
            box_alpha=1,
            scale_loc="top",
            font_properties=font_properties,
        )
        self.ax.add_artist(scalebar)

    def annotate_crs(self) -> None:
        alpha = 0.8
        self.ax.text(
            0.0225,
            0,
            f"{self.crs_name}",
            # + "\n\n© Lukas Greßhake 2024",
            alpha=alpha,
            fontsize=self.fontsizes_map["crs_annotate"],
            transform=self.ax.transAxes,
        )

    def add_legend(self) -> None:
        # Add the legend to the plot for the shapefiles, handles created above in function
        if self.short == "lauspree":
            self.ax.legend(
                handles=self.handles,
                loc="upper right",
                frameon=False,
                fontsize=self.fontsizes_map["legend"],
            )
        if self.short == "ingo":
            self.ax.legend(
                handles=self.handles,
                loc="lower left",
                frameon=False,
                fontsize=self.fontsizes_map["legend"],
            )

    def annotate_categories(self) -> None:
        self.fig.text(
            s=self.translations[self.language]["annotation_categories"]["text"],
            transform=plt.gca().transAxes,
            x=0.715,
            y=0.75,
            fontsize=12,
            ha="left",
            va="bottom",
            bbox=dict(facecolor="white", alpha=0.7, edgecolor="black"),
            in_layout=True,
        )

    def add_category_coding_legend(self) -> None:
        """
        Adds a text-based legend explaining the meaning of two-digit category codes.
        """
        # Invisible dummy for spacing, if needed
        dummy_patch = Patch(facecolor="white", edgecolor="white")

        explanation_lines = [
            "Two-digit category code:",
            "  1 = Exclusion area",
            "  2 = Restricted area",
            "  3 = Free of restrictions",
            "First digit: planning law",
            "Second digit: stakeholder perspective",
        ]

        # Create fake legend handles with text as labels
        handles = [dummy_patch for _ in explanation_lines]
        labels = explanation_lines

        self.ax.legend(
            handles=handles,
            labels=labels,
            loc="lower left",
            title="Category Coding",
            frameon=True,
            framealpha=0.9,
            fontsize=10,
            title_fontsize=11,
            handlelength=0,
            handletextpad=0,
            borderpad=1,
        )

    def set_title(
        self,
        input_data: Literal["raster", "shape"],
        energy: str,
        landscape: str = None,
        category: str = None,
        field: str = None,
        id_nr: int = None,
        cluster: int = None,
        agreement: str = None,
        match: bool = False,
        comparison: bool = False,
        restriction: str = None,
        level: str = None,
    ) -> None:
        language = self.language

        energy_names = {
            ("wind", "en"): "wind energy",
            ("wind", "de"): "Windenergie",
            ("pv", "en"): "photovoltaic energy",
            ("pv", "de"): "Freiflächenphotovoltaik",
        }

        energy_name = energy_names[(energy, language)]

        if landscape is not None:
            label_set = "map_landscapes_survey"
            landscape_name = landscape
            translation_vars = {
                "landscape_name": landscape_name,
                "samplesize": self.samplesize,
            }
        elif category is not None:
            label_set = "map_category"
            n_category = self.get_count("category")[category]
            category_name = self.translations_columns[self.language]["category"][
                category
            ]
            translation_vars = {
                "category_name": (
                    category_name.lower() if self.language == "en" else category_name
                ),
                "n_category": n_category,
            }
        elif field is not None:
            label_set = "map_field"
            n_field = self.get_count("field")[field]
            field_name = self.translations_columns[self.language]["field"][field]
            translation_vars = {
                "field_name": (
                    field_name.lower() if self.language == "en" else field_name
                ),
                "n_field": n_field,
            }
        elif id_nr is not None:
            label_set = "map_id"
            translation_vars = {"id_nr": str(id_nr)}
        elif cluster is not None:
            label_set = "map_cluster"
            cluster_id_dict = self.get_cluster_ids()
            n_cluster = len(cluster_id_dict[str(cluster)])
            cluster_name = str(int(cluster) + 1)
            translation_vars = {
                "cluster_name": cluster_name,
                "n_cluster": n_cluster,
            }
        elif agreement == "merged":
            label_set = "map_agreement_merged"
            translation_vars = {"samplesize": self.samplesize}
        elif agreement == "exc":
            label_set = "map_agreement_exc"
            translation_vars = {"samplesize": self.samplesize}
        elif agreement == "res":
            label_set = "map_agreement_res"
            translation_vars = {"samplesize": self.samplesize}
        elif agreement == "free":
            label_set = "map_agreement_free"
            translation_vars = {"samplesize": self.samplesize}
        elif match:
            label_set = "map_match"
            translation_vars = {"samplesize": self.samplesize}
        elif comparison:
            label_set = "map_comparison"
            translation_vars = {"samplesize": self.samplesize}
        elif restriction == "exc":
            label_set = "map_restriction_exc"
            translation_vars = {"level": level}
        elif restriction == "res":
            label_set = "map_restriction_res"
            translation_vars = {"level": level}
        elif restriction == "free":
            label_set = "map_restriction_free"
            translation_vars = {"level": level}
        elif restriction == "merged":
            label_set = "map_restriction_full"
            translation_vars = {}
        else:
            label_set = "map_all"
            translation_vars = {"samplesize": self.samplesize}

        if input_data == "raster":
            translation_vars.update(
                {
                    "energy_name": energy_name,
                    "region": self.region,
                    "minval": self.minval,
                    "maxval": self.maxval,
                }
            )
        elif input_data == "shape":
            translation_vars.update(
                {
                    "energy_name": energy_name,
                    "region": self.region,
                }
            )

        self.ax.set_title(
            self.translate(label_set, "title", **translation_vars),
            fontweight="bold",
            size=self.fontsizes_map["title"],
            pad=25,
            loc="center",
        )

    def save_fig(
        self,
        energy: str,
        landscape: str = None,
        category: str = None,
        field: str = None,
        id_nr: int = None,
        cluster: int = None,
        agreement: str = None,
        match: bool = False,
        comparison: bool = False,
        restriction: str = None,
        level: str = None,
        save: bool = False,
    ) -> None:

        if landscape is not None:
            save_fn = f"{self.outpaths['plots']}maps_landscape/{self.short}_{landscape}_{energy}_{self.language}.png"
        elif category is not None:
            save_fn = f"{self.outpaths['plots']}maps_category/{self.short}_{category}_{energy}_{self.language}.png"
        elif field is not None:
            save_fn = f"{self.outpaths['plots']}maps_field/{self.short}_{field}_{energy}_{self.language}.png"
        elif id_nr is not None:
            save_fn = f"{self.outpaths['plots']}maps_id/{self.short}_ID{str(id_nr)}_{energy}_{self.language}.png"
        elif cluster is not None:
            save_fn = f"{self.outpaths['plots']}maps_cluster/{self.short}_cluster{str(cluster)}_{energy}_{self.language}.png"
        elif agreement is not None:
            save_fn = f"{self.outpaths['plots']}comparison/{self.short}_agreement_{agreement}_{energy}_{self.language}.png"
        elif match:
            save_fn = f"{self.outpaths['plots']}comparison/{self.short}_match_{energy}_{self.language}.png"
        elif comparison:
            save_fn = f"{self.outpaths['plots']}comparison/{self.short}_comparison_{energy}_{self.language}.png"
        elif restriction is not None:
            save_fn = f"{self.outpaths['plots']}restrictions/{self.short}_{energy}_{restriction}_{level}_{self.language}.png"
        else:
            save_fn = f"{self.outpaths['plots']}maps_all/{self.short}_{energy}_{self.language}.png"

        if save:
            self.check_existing_directory(save_fn)
            plt.savefig(save_fn, dpi=self.dpi, bbox_inches="tight")

    def plot(
        self,
        input_data: Literal["raster", "shape"],
        energy: str,
        landscape: str = None,
        category: str = None,
        field: str = None,
        id_nr: int = None,
        cluster: int = None,
        agreement: str = None,
        match: bool = False,
        comparison: bool = False,
        restriction: str = None,
        level: str = None,
        plot_county: bool = False,
        plot_texc: bool = True,
        plot_wea: bool = False,
        plot_wea_zones: bool = False,
        language: str = "en",
        save: bool = False,
    ):
        # Temporarily enable LaTeX rendering for this plot
        rcParams["text.usetex"] = True  # Turn on LaTeX rendering

        rcParams["font.family"] = (
            "sans-serif"  # Font family (e.g., 'serif', 'sans-serif')
        )
        rcParams["font.serif"] = ["DejaVu Sans"]  # Specific sans font

        self.handles = (
            []
        )  # Reset handles at the start of each plot (otherwise the legend handles pile up for consecutive plot calls)
        self.set_language(language)
        start_time = time.perf_counter()

        self.subplot()

        if input_data == "raster":
            self.read_raster(
                energy,
                landscape,
                category,
                field,
                id_nr,
                cluster,
                agreement,
                match,
                comparison,
            )
            self.plot_raster(energy, agreement, match, comparison)
        elif input_data == "shape":
            self.read_shape(energy, restriction, level)
            self.plot_shape(restriction)
        else:
            raise ValueError(f"Invalid value for input_data: {input_data}")

        if comparison:
            self.annotate_categories()
            self.add_category_coding_legend()

        # plot aoi shapefile
        self.plot_aoi()

        # plot county boundaries (Landkreisgrenzen) if necessary
        if plot_county:
            self.plot_aoi_county()

        # plot the wind energy suitability zones for wind energy in Lausitz-Spreewald
        if plot_wea_zones:
            if energy == "wind" and self.short == "lauspree":
                self.plot_wind_zones()

        # plot the excluded areas (built up areas, water bodies, relief)
        if plot_texc:
            self.plot_texc()

        # plot capital cities of counties
        self.plot_cities()

        if plot_wea:
            self.plot_wea()

        # remove ticks and labels of map
        self.xy_labels_ticks()
        # add north arrow as image
        self.north_arrow()
        # add inset map with germany overview
        self.inset_map()
        if input_data == "raster":
            # add colorbar
            self.colorbar(energy, agreement, match, comparison)
        # add scalebar
        self.scalebar()
        # add crs annotation as text
        self.annotate_crs()
        # if input_data == "raster":
        # set title for plot
        self.set_title(
            input_data,
            energy,
            landscape,
            category,
            field,
            id_nr,
            cluster,
            agreement,
            match,
            comparison,
            restriction,
            level,
        )

        # add legend
        self.add_legend()

        # remove spines from map layout
        self.ax.spines[:].set_visible(False)

        plt.tight_layout()

        self.save_fig(
            energy,
            landscape,
            category,
            field,
            id_nr,
            cluster,
            agreement,
            match,
            comparison,
            restriction,
            level,
            save,
        )

        plt.show()

        end_time = time.perf_counter()
        print(f"plot completed in {end_time - start_time:0.2f} seconds")

        # Turn off LaTeX rendering for the rest of the script
        rcParams["text.usetex"] = False  # Turn off LaTeX rendering

    def plot_energy_comparison(
        self,
        input_data: Literal["raster", "shape"],
        landscape: str = None,
        category: str = None,
        field: str = None,
        id_nr: int = None,
        cluster: int = None,
        restriction: str = None,
        level: str = None,
        plot_county: bool = False,
        plot_texc: bool = True,
        plot_wea: bool = False,
        plot_wea_zones: bool = False,
        region_title: bool = True,
        language: str = "en",
        save: bool = False,
    ) -> None:
        """Plots both wind and PV energy maps side by side using subplots."""

        # Temporarily enable LaTeX rendering for this plot
        rcParams["text.usetex"] = True  # Turn on LaTeX rendering
        rcParams["font.family"] = "sans-serif"
        rcParams["font.serif"] = ["DejaVu Sans"]  # Specific sans font

        self.set_language(language)
        start_time = time.perf_counter()

        fig, axes = plt.subplots(1, 2, figsize=(20, 10), constrained_layout=True)
        titles_letter = iter(string.ascii_uppercase)

        for ax, energy in zip(axes, ["wind", "pv"]):
            self.handles = []  # Reset handles at the start of each plot
            self.ax = ax  # Assign the current axis to self.ax for compatibility with existing methods
            self.fig = fig

            energy_names = {
                ("wind", "en"): "Wind energy",
                ("wind", "de"): "Windenergie",
                ("pv", "en"): "Photovoltaic energy",
                ("pv", "de"): "Freiflächenphotovoltaik",
            }

            energy_name = energy_names[(energy, language)]

            if input_data == "raster":
                self.read_raster(energy, landscape, category, field, id_nr, cluster)
                self.plot_raster(energy=energy)
            if input_data == "shape":
                self.read_shape(energy, restriction, level)
                self.plot_shape(restriction)

            self.plot_aoi()
            if plot_county:
                self.plot_aoi_county()
            if plot_texc:
                self.plot_texc()
            if plot_wea:
                self.plot_wea()
            self.plot_cities()

            # Additional plots or overlays specific to wind energy
            if energy == "wind" and self.short == "lauspree":
                if plot_wea_zones:
                    self.plot_wind_zones()

            # Remove ticks and labels of map
            self.xy_labels_ticks()
            # Add title for each subplot

            title_prefix = (
                f"{self.region} - {energy_name}" if region_title else f"{energy_name}"
            )
            if landscape is not None:
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\n{self.translations[self.language]["map_general"]["landscape"]} {landscape}"
                )
                save_fn = f"{self.outpaths['plots']}/maps_landscape/comparison_{self.short}_{landscape}_{self.language}.png"
            elif category is not None:
                n_category = self.get_count("category")[category]
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\n{self.translations[self.language]["map_general"]["category"]}: {self.translations_columns[self.language]["category"][category]} (n={n_category})"
                )
                save_fn = f"{self.outpaths['plots']}/maps_field/comparison_{self.short}_{category}_{self.language}.png"

            elif field is not None:
                n_field = self.get_count("field")[field]
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\n{self.translations[self.language]["map_general"]["field"]}: {self.translations_columns[self.language]["field"][field]} (n={n_field})"
                )
                save_fn = f"{self.outpaths['plots']}/maps_field/comparison_{self.short}_{field}_{self.language}.png"

            elif id_nr is not None:
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\nID{str(id_nr)}"
                )
                save_fn = f"{self.outpaths['plots']}/maps_id/comparison_{self.short}_{str(id_nr)}_{self.language}.png"

            elif cluster is not None:
                cluster_id_dict = self.get_cluster_ids()
                n_cluster = len(cluster_id_dict[str(cluster)])
                title = (
                    rf"$\mathbf{{{next(titles_letter)}\ }}$"
                    + f"{title_prefix}\nCluster {str(cluster+1)} (n={n_cluster})"
                )
                save_fn = f"{self.outpaths['plots']}/maps_cluster/comparison_{self.short}_{str(cluster+1)}_{self.language}.png"

            else:
                title_text = (
                    f"{title_prefix} (N = {self.samplesize})"
                    if input_data == "raster"
                    else f"{title_prefix}"
                )
                title = rf"$\mathbf{{{next(titles_letter)}\ }}$" + title_text
                save_fn = f"{self.outpaths['plots']}/maps_all/comparison_{self.short}_{input_data}_{self.language}.png"

            self.ax.set_title(
                title,
                loc="left",
                size=self.fontsizes_map["title"],
                pad=25,
            )

            self.north_arrow()
            self.inset_map()
            if input_data == "raster":
                self.colorbar(energy=energy)
            self.scalebar()
            self.annotate_crs()
            self.add_legend()
            self.ax.spines[:].set_visible(False)

            if self.short == "ingo":
                x = 0.05
                y = 1.06
            if self.short == "lauspree":
                x = 0
                y = 1.06

            if input_data == "raster":
                print(f"{energy}:\nminval = {self.minval}\nmaxval = {self.maxval}")

        if save:
            self.check_existing_directory(save_fn)
            plt.savefig(save_fn, dpi=self.dpi, bbox_inches="tight")

        plt.show()

        end_time = time.perf_counter()
        print(f"Comparison plot completed in {end_time - start_time:0.2f} seconds")

        # Turn off LaTeX rendering for the rest of the script
        rcParams["text.usetex"] = False  # Turn off LaTeX rendering

    def plot_naked(
        self,
        energy: str,
        save: bool = False,
    ) -> None:
        self.read_raster(energy)
        self.subplot()

        # plot raster as image
        self.plot_raster()

        self.plot_aoi()

        # remove spines from map layout
        self.ax.spines[:].set_visible(False)

        # remove ticks and labels of map
        self.xy_labels_ticks()

        self.save_fig(energy, save)

    ###RESTRICTIONS###

    def validate_inputs(
        self,
        energy: str = None,
        restrictions: Union[str, List[str]] = None,
    ) -> None:
        if energy and energy not in self.energy:
            raise ValueError(
                f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}"
            )
        if restrictions:
            restrictions = self.convert_string_to_list(restrictions)
            for restriction in restrictions:
                if restriction not in self.key_list_restrictions:
                    raise ValueError(
                        f"Invalid value for restriction: {restriction}.\n\nExpected one of {self.key_list_restrictions}"
                    )

    def read_shape_lq(self) -> gpd.GeoSeries:
        return gpd.read_file(f"{self.outpaths['full']}LQ.shp")

    def select_restrictions_shape(
        self,
        energy: str,
        restrictions: str,
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> gpd.GeoDataFrame:
        restrictions = self.convert_string_to_list(restrictions)
        self.validate_inputs(energy=energy, restrictions=restrictions)

        restriction_shapes = {}
        for restriction in restrictions:
            save_fn = f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_{restriction}_base.shp"
            plot_title = f"Shape for {energy} {restriction} in {self.region}"
            if not self.overwrite_check(save_fn, silent, overwrite, overwrite_all):
                shp = gpd.read_file(save_fn)
                if plotter:
                    self.quick_plot("shape", shp, plot_title)
                restriction_shapes[restriction] = shp
                continue

            # actually creating file from here
            start_time = time.perf_counter()
            restriction_ac_list = self.area_codes_restriction[energy][restriction]
            shp_lq = self.read_shape_lq()
            selected_shp = shp_lq[shp_lq["AREA_CODE"].isin(restriction_ac_list)]

            if save:
                self.check_existing_directory(save_fn)
                selected_shp.to_file(save_fn, driver="ESRI Shapefile", mode="w")

            print(
                f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
            )
            restriction_shapes[restriction] = selected_shp

        return restriction_shapes

    def dissolve_texc(
        self,
        save: bool = False,
        silent: bool = True,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> gpd.GeoSeries:
        save_fn = f"{self.outpaths['lq']}EXC_dissolved.shp"
        if not self.overwrite_check(save_fn, silent, overwrite, overwrite_all):
            shp_texc = gpd.read_file(save_fn)
            return shp_texc

        start_time = time.perf_counter()
        shp_texc = gpd.read_file(f"{self.outpaths["lq"]}EXC.shp").dissolve()[
            ["geometry"]
        ]
        shp_texc["status"] = "technical exclusion"

        if save:
            self.check_existing_directory(save_fn)
            shp_texc.to_file(save_fn, driver="ESRI Shapefile", mode="w")

        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return shp_texc

    def dissolve_shp(
        self,
        energy: str,
        restrictions: Union[str, List[str]],
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> Dict[str, gpd.GeoSeries]:
        restrictions = self.convert_string_to_list(restrictions)
        self.validate_inputs(energy=energy, restrictions=restrictions)

        dissolved_shapes = {}
        for restriction in restrictions:
            save_fn = f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_{restriction}_dissolved.shp"
            plot_title = f"Dissolved shape for {energy} {restriction} in {self.region}"
            if not self.overwrite_check(save_fn, silent, overwrite, overwrite_all):
                shp = gpd.read_file(save_fn)
                if plotter:
                    self.quick_plot("shape", shp, plot_title)
                dissolved_shapes[restriction] = shp
                continue

            # actually creating file from here
            start_time = time.perf_counter()
            shp = self.select_restrictions_shape(
                energy,
                restriction,
                save=True,
                plotter=False,
                silent=True,
                overwrite=overwrite_all,
                overwrite_all=overwrite_all,
            )[restriction]
            shp_dissolved = shp.dissolve()
            if plotter:
                self.quick_plot(
                    "shape",
                    shp_dissolved,
                    f"Dissolved shape for {energy} {restriction} in {self.region}",
                )
            if save:
                self.check_existing_directory(save_fn)
                shp_dissolved[["geometry"]].to_file(
                    save_fn, driver="ESRI Shapefile", mode="w"
                )
            print(
                f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
            )

            dissolved_shapes[restriction] = shp_dissolved[["geometry"]]

        return dissolved_shapes

    def overlay_shapes_restriction(
        self,
        energy: str,
        restrictions: Union[str, List[str]] = None,
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> Union[gpd.GeoSeries, Dict[str, gpd.GeoSeries]]:
        restrictions = self.convert_string_to_list(restrictions)
        if not restrictions:
            restrictions = ["exc", "res", "free"]
        self.validate_inputs(energy=energy, restrictions=restrictions)

        overlays = {}
        dissolved_shapes = self.dissolve_shp(
            energy,
            restrictions,
            save=True,
            plotter=False,
            silent=True,
            overwrite=overwrite_all,
            overwrite_all=overwrite_all,
        )
        texc = self.dissolve_texc(
            save=True,
            silent=True,
            overwrite=False,
            overwrite_all=False,
        )

        for restriction in restrictions:
            save_fn = f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_{restriction}_overlay.shp"
            plot_title = f"Overlayed shape for {energy} {restriction} in {self.region}"
            if not self.overwrite_check(save_fn, silent, overwrite, overwrite_all):
                shp = gpd.read_file(save_fn)
                if plotter:
                    self.quick_plot("shape", shp, plot_title)
                overlays[restriction] = shp
                continue

            # actually creating file from here
            start_time = time.perf_counter()

            if restriction == "exc":
                layers_dict = {
                    "exc": [
                        dissolved_shapes["exc"],
                        texc,
                    ],
                }
            elif restriction == "res":
                layers_dict = {
                    "res": [
                        dissolved_shapes["res"],
                        dissolved_shapes["exc"],
                        texc,
                    ],
                }
            elif restriction == "free":
                layers_dict = {
                    "free": [
                        dissolved_shapes["free"],
                        dissolved_shapes["exc"],
                        dissolved_shapes["res"],
                        texc,
                    ],
                }
            else:
                raise ValueError(f"Invalid restriction value: {restriction}")

            # overlay shapefiles
            overlay = layers_dict[restriction][0]
            for layer in layers_dict[restriction][1:]:
                overlay = overlay.overlay(layer, how="difference")
            if plotter:
                self.quick_plot("shape", overlay, plot_title)
            if save:
                self.check_existing_directory(save_fn)
                overlay.to_file(save_fn, driver="ESRI Shapefile", mode="w")
            print(
                f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
            )

            overlays[restriction] = overlay

        if len(overlays) == 1:
            return overlays[restriction[0]]
        return overlays

    def merge_full_restriction_map(
        self,
        energy: str,
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> gpd.GeoSeries:
        self.validate_inputs(energy=energy)
        save_fn = f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_merged_full.shp"
        self.check_existing_directory(save_fn)
        plot_title = f"Restriction map for {energy} in {self.region}"
        if not self.overwrite_check(save_fn, silent, overwrite, overwrite_all):
            shp = gpd.read_file(save_fn)
            if plotter:
                self.quick_plot("shape", shp, plot_title, color_shape=True, texc=True)
            return shp

        # actually creating file from here
        start_time = time.perf_counter()
        restrictions = {
            "exc": "exc",
            "res": "res",
            "free": "free",
        }

        # Get all overlays at once
        overlays = self.overlay_shapes_restriction(
            energy,
            restrictions=list(restrictions.keys()),
            save=True,
            plotter=False,
            silent=True,
            overwrite=overwrite_all,
            overwrite_all=overwrite_all,
        )
        shp_list = []
        for restriction, status in restrictions.items():
            shp = overlays[restriction]
            shp["status"] = status
            shp_list.append(shp)
        shp_restrictions_merged = gpd.pd.concat(shp_list)
        if plotter:
            self.quick_plot(
                "shape",
                shp_restrictions_merged,
                plot_title,
                color_shape=True,
                texc=True,
            )
        if save:
            shp_restrictions_merged.to_file(save_fn, driver="ESRI Shapefile", mode="w")
        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return shp_restrictions_merged

    def create_pv_centroids(
        self,
        energy: Literal["pv"] = "pv",
        restriction: Literal["free"] = "free",
        save: bool = False,
        plotter: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ) -> Union[gpd.GeoDataFrame, gpd.GeoDataFrame]:
        # error handling
        if energy != "pv":
            raise ValueError(f"Invalid value for energy: {energy}.\n\nExpected 'pv'")
        if restriction != "free":
            raise ValueError(
                f"Invalid value for restriction: {restriction}.\n\nExpected 'free'"
            )
        save_fn_centroid = f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_{restriction}_centroid.shp"
        save_fn_filtered = f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_{restriction}_filtered_centroids.shp"
        self.check_existing_directory(save_fn_filtered)

        if not self.overwrite_check(save_fn_filtered, silent, overwrite, overwrite_all):
            centroids = gpd.read_file(save_fn_centroid)
            filtered = gpd.read_file(save_fn_filtered)
            if plotter:
                self.quick_plot("shape", centroids, f"{energy} {restriction} centroids")
                self.quick_plot("shape", filtered, f"{energy} {restriction} filtered")
            return centroids, filtered

        # actually creating file from here
        start_time = time.perf_counter()
        # load shapefile
        shp = self.overlay_shapes_restriction(
            energy=energy,
            restriction=restriction,
            save=True,
            plotter=False,
            silent=True,
            overwrite=overwrite_all,
            overwrite_all=overwrite_all,
        )
        # explode shapefile to get unique polygons again
        shp_exploded = shp.explode(index_parts=False).reset_index(drop=True)
        shp_exploded["area"] = shp_exploded.geometry.area

        # filter the polygons for area greater than 1ha (minimum size for one pv plant)
        shp_filtered = shp_exploded[shp_exploded["area"] > 10000].copy()
        shp_filtered["centroid"] = (
            shp_filtered.geometry.representative_point()
        )  # representative_point(): Always finds a point that lies within the polygon’s actual boundaries, avoiding holes.
        shp_filtered["lon_centroid"] = shp_filtered["centroid"].x
        shp_filtered["lat_centroid"] = shp_filtered["centroid"].y

        centroids_gdf = shp_filtered[["centroid"]].set_geometry("centroid")

        if plotter:
            self.quick_plot("shape", centroids_gdf, f"{energy} {restriction} centroids")
            self.quick_plot("shape", shp_filtered, f"{energy} {restriction} filtered")
        if save:
            self.check_existing_directory(save_fn_centroid)
            self.check_existing_directory(save_fn_filtered)
            shp_filtered = shp_filtered.drop(columns=["centroid"])
            centroids_gdf.to_file(save_fn_centroid, driver="ESRI Shapefile", mode="w")
            shp_filtered.to_file(save_fn_filtered, driver="ESRI Shapefile", mode="w")
        print(
            f"Done! Created file {save_fn_filtered.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return centroids_gdf, shp_filtered

    ###ENDPRODUKT###

    def prepare_shape_restriction_numerical(
        self,
        energy: str,
        how: Literal["100", "1"],
        save: bool = False,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ):
        if energy not in self.energy:
            raise ValueError(
                f"Invalid value for energy: {energy}.\n\nExpected one of {self.energy}"
            )
        save_fn = f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_restriction_numerical_{how}.shp"
        if not self.overwrite_check(save_fn, silent, overwrite, overwrite_all):
            shp = gpd.read_file(save_fn)
            return shp

        start_time = time.perf_counter()
        shp_restrictions = self.merge_full_restriction_map(
            energy=energy,
            save=True,
            plotter=False,
            silent=True,
            overwrite=False,
            overwrite_all=False,
        )

        if how == "100":
            numerical_dict = {
                "exc": 100,
                "res": 200,
                "free": 300,
            }
        elif how == "1":
            numerical_dict = {
                "exc": 1,
                "res": 2,
                "free": 3,
            }

        shp_restrictions["status"] = shp_restrictions["status"].map(numerical_dict)

        if save:
            self.check_existing_directory(save_fn)
            shp_restrictions.to_file(save_fn, driver="ESRI Shapefile", mode="w")

        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return shp_restrictions

    def rasterize_shape_restrictions(
        self,
        energy: str,
        how: Literal["100", "1"],
        save: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ):
        save_fn = f"{self.outpaths['restriction']}raster/{self.short}_{energy}_restriction_numerical_{how}.tif"
        if not self.overwrite_check(save_fn, silent, overwrite, overwrite_all):
            with rio.open(save_fn) as src:
                raster = src.read(1)
            return raster

        start_time = time.perf_counter()
        aoi = gpd.read_file(self.filepaths["aoi"])
        shp_complete = self.prepare_shape_restriction_numerical(
            energy,
            how=how,
            save=True,
            silent=True,
            overwrite=overwrite_all,
            overwrite_all=overwrite_all,
        )

        if save:
            self.check_existing_directory(save_fn)
            raster_restriction = self.create_raster(
                shp_complete,
                "status",
                save_fn,
                aoi,
                100,
                self.crs,
                True,
            )

        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return raster_restriction

    def agreement(
        self,
        energy: str,
        save: bool = False,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ):
        save_fn = f"{self.outpaths['restriction']}raster/raster_endprodukt/{self.short}_{energy}_merged_agreement.tif"

        if not self.overwrite_check(save_fn, silent, overwrite, overwrite_all):
            with rio.open(save_fn) as src:
                raster = src.read(1)
            return raster

        start_time = time.perf_counter()
        raster_survey_path = f"{self.outpaths['raster']}raster_final/{self.short}_landscapes_{energy}_mean.tif"
        raster_restriction_path = f"{self.outpaths['restriction']}raster/{self.short}_{energy}_restriction_numerical_100.tif"
        with rio.open(raster_survey_path) as src1, rio.open(
            raster_restriction_path
        ) as src2:
            raster_survey = src1.read(1)
            raster_restrictions = src2.read(1)
            nodata_survey = src1.nodata
            nodata_restrictions = src2.nodata

            # Create the combined raster with the desired logic
            raster_combined = np.where(
                (raster_survey == nodata_survey)
                | (raster_restrictions == nodata_restrictions),
                nodata_survey,  # If either raster is nodata → assign nodata
                np.where(
                    raster_restrictions == 0,
                    0,  # If raster_restrictions is 0 → assign 0
                    raster_survey + raster_restrictions,  # Otherwise, add the values
                ),
            )

        # Get the meta from one of the source rasters
        with rio.open(
            f"{self.outpaths['raster']}raster_final/{self.short}_landscapes_{energy}_mean.tif"
        ) as src:
            meta = src.meta.copy()
            meta.update({"nodata": 0})

        if save:
            self.check_existing_directory(save_fn)
            with rio.open(save_fn, "w", **meta) as dst:
                dst.write(raster_combined, 1)

        print(
            f"Done! Created file {save_fn.split('/')[-1]} in {time.perf_counter() - start_time:0.2f} seconds"
        )

        return raster_combined

    def agreement_single(
        self,
        energy: str,
        restrictions: str,
        save: bool = True,
        silent: bool = False,
        overwrite: bool = False,
        overwrite_all: bool = False,
    ):
        save_fn = f"{self.outpaths['restriction']}raster/raster_endprodukt/{self.short}_{energy}_{restrictions}_agreement.tif"
        self.check_existing_directory(save_fn)
        raster_path = f"{self.outpaths['raster']}raster_final/{self.short}_landscapes_{energy}_mean.tif"
        shape_path = f"{self.outpaths['restriction']}shapes/{self.short}_{energy}_{restrictions}_overlay.shp"

        gdf = gpd.read_file(shape_path)

        with rio.open(raster_path) as src:
            shapes = [
                mapping(geom) for geom in gdf.geometry
            ]  # convert the geometry to GeoJSON format
            out_image, out_transform = mask(src, shapes, crop=True)  # clip the raster
            out_meta = src.meta.copy()
            out_meta.update(
                {
                    "driver": "GTiff",
                    "height": out_image.shape[1],
                    "width": out_image.shape[2],
                    "transform": out_transform,
                }
            )
        if save:
            with rio.open(save_fn, "w", **out_meta) as dest:
                dest.write(out_image)

    def classify_raster_survey(
        self,
        energy: str,
    ):
        save_fn = f"{self.outpaths['raster']}raster_endprodukt/{self.short}_landscapes_{energy}_classified.tif"
        self.check_existing_directory(save_fn)
        raster_path = f"{self.outpaths['raster']}raster_final/{self.short}_landscapes_{energy}_mean.tif"

        # Define classification bins (thresholds)
        bins = [33.33, 66.66, 100]  # Values at bin edges
        class_values = [1, 2, 3]  # Class labels

        with rio.open(raster_path) as src:
            raster = src.read(1)
            classified_raster = np.digitize(raster, bins, right=True) + 1

            # Ensure NoData is correctly assigned
            classified_raster[np.isnan(raster)] = 0  # Replace NaNs with nodata value

            out_meta = src.meta.copy()
            out_meta.update({"dtype": "uint8", "nodata": 0})

        with rio.open(save_fn, "w", **out_meta) as dest:
            dest.write(classified_raster, 1)

    def comparison(self, energy: str):
        save_fn_match = f"{self.outpaths['restriction']}raster/raster_endprodukt/{self.short}_{energy}_match_categorical.tif"
        save_fn_comparison = f"{self.outpaths['restriction']}raster/raster_endprodukt/{self.short}_{energy}_comparison_categorical.tif"
        self.check_existing_directory(save_fn_match)
        self.check_existing_directory(save_fn_comparison)
        # File paths
        raster_survey_path = f"{self.outpaths['raster']}raster_endprodukt/{self.short}_landscapes_{energy}_classified.tif"  # Contains values [1,2,3]
        raster_restrictions_path = f"{self.outpaths['restriction']}raster/{self.short}_{energy}_restriction_numerical_1.tif"  # Contains values [0,1,2,3]

        # Open both rasters
        with rio.open(
            raster_survey_path,
            "r+",
        ) as src1, rio.open(
            raster_restrictions_path,
            "r+",
        ) as src2:
            if src2.nodata is None or np.isnan(src2.nodata):
                src2.nodata = 0
            # Read raster data
            raster1 = src1.read(1)  # First raster survey
            raster2 = src2.read(1)  # Second raster restrictions
            raster2 = np.where(np.isnan(raster2), 0, raster2)

            # Get nodata values
            nodata1 = src1.nodata
            nodata2 = src2.nodata

            print(f"NoData value for raster_survey: {src1.nodata}")
            print(f"Metadata for raster_survey: {src1.meta}")
            print(f"NoData value for raster_restrictions: {src2.nodata}")
            print(f"Metadata for raster_restrictions: {src2.meta}")

        # Ensure both rasters have the same shape
        if raster1.shape != raster2.shape:
            raise ValueError(
                f"Rasters have different dimensions: {raster1.shape} vs {raster2.shape}"
            )

        # Create result raster with the classification logic
        result_raster = np.where(
            (raster1 == nodata1) | (raster2 == nodata2),
            nodata1,
            np.where(raster1 == raster2, 2, 1),
        )

        encoded_values = np.where(
            (raster1 == nodata1) | (raster2 == nodata2),
            nodata1,  # If either raster is nodata → assign nodata
            raster1 * 10 + raster2,  # Example: 12 means r1=1, r2=2
        )

        # Copy metadata from one raster
        out_meta = src1.meta.copy()
        out_meta.update(
            {"dtype": "uint8", "nodata": src1.nodata}
        )  # Ensure proper datatype

        # Save the result raster with match values
        with rio.open(save_fn_match, "w", **out_meta) as dest:
            dest.write(result_raster.astype(np.uint8), 1)
        with rio.open(save_fn_comparison, "w", **out_meta) as dest:
            dest.write(encoded_values.astype(np.uint8), 1)

        # save comparison differences as table
        # Flatten arrays
        flat_r1 = raster1.flatten()
        flat_r2 = raster2.flatten()
        # Filter out NoData and (0, 0) values
        valid_mask = (
            (flat_r1 != nodata1)
            & (flat_r2 != nodata2)
            & ~((flat_r1 == 0) & (flat_r2 == 0))
        )
        # Count unique value combinations
        unique_pairs = Counter(zip(flat_r1[valid_mask], flat_r2[valid_mask]))

        # Convert to DataFrame for easier analysis
        df = pd.DataFrame(list(unique_pairs.items()), columns=["Value Pair", "Count"])
        df[["Raster_Survey_Value", "Raster_Restriction_Value"]] = pd.DataFrame(
            df["Value Pair"].tolist(), index=df.index
        )
        df = df.drop(columns=["Value Pair"])  # Remove tuple column

        # **Remove remaining NaN values**
        df = df.dropna()  # Drops rows with NaN
        df = df.astype(
            {"Raster_Survey_Value": int, "Raster_Restriction_Value": int}
        )  # Convert back to int

        # **Remove rows where restriction value is 0**
        df = df[df["Raster_Restriction_Value"] != 0]
        df.reset_index(inplace=True, drop=True)
        print(df)

        df.to_csv(
            f"{self.outpaths['excel']}{self.short}_{energy}_comparison_difference_survey_restriction.csv",
            index=False,
        )


filepaths_ingo = {
    "lq_table": "X:/SmartArea/Tabellen/LQ_ingo.xlsx",
    "shapes": "X:/SmartArea/Shapes/lauspree/*.shp",
    "csv": "X:/SmartArea/Tabellen/ingo_complete.csv",
    "aoi": "X:/SmartArea/python/gis_source/ingo/aoi.shp",
    "aoi_county": "X:/SmartArea/python/gis_source/ingo/aoi_county.shp",
    "wind_zones": "",  # no designated wind areas in Ingolstadt
    "wea": "X:/SmartArea/python/gis_source/ingo/wea.shp",
    "cities": "X:/SmartArea/python/gis_source/ingo/cities.shp",
}

outpaths_ingo = {
    "lq": "X:/SmartArea/python/gis_export/ingo/lq/shapes_lq/",
    "ls": "X:/SmartArea/python/gis_export/ingo/lq/shapes_ls/",
    "full": "X:/SmartArea/python/gis_export/ingo/lq/",
    "excel": "X:/SmartArea/python/data_export/excel/",
    "shape": "X:/SmartArea/python/gis_export/ingo/survey/shapes/",
    "raster": "X:/SmartArea/python/gis_export/ingo/survey/raster/",
    "plots": "X:/SmartArea/python/plots/ingo/",
    "charts": "X:/SmartArea/python/plots/charts/",
    "restriction": "X:/SmartArea/python/gis_export/ingo/restrictions/",
}

ingo = CodeComplete(
    filepaths=filepaths_ingo,
    region="Ingolstadt",
    short="ingo",
    crs="EPSG:25832",
    crs_name="ETRS 1989 UTM Zone 32N",
    outpaths=outpaths_ingo,
)

filepaths_lauspree = {
    "lq_table": "X:/SmartArea/Tabellen/LQ_lauspree.xlsx",
    "shapes": "X:/SmartArea/Shapes/lauspree/*.shp",
    "csv": "X:/SmartArea/Tabellen/lauspree_complete.csv",
    "aoi": "X:/SmartArea/python/gis_source/lauspree/aoi.shp",
    "aoi_county": "X:/SmartArea/python/gis_source/lauspree/aoi_county.shp",
    "wind_zones": "X:/SmartArea/python/gis_source/lauspree/wind_suitability_zone.shp",
    "wea": "X:/SmartArea/python/gis_source/lauspree/wea.shp",
    "cities": "X:/SmartArea/python/gis_source/lauspree/cities.shp",
}

outpaths_lauspree = {
    "lq": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/",
    "ls": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_ls/",
    "full": "X:/SmartArea/python/gis_export/lauspree/lq/",
    "excel": "X:/SmartArea/python/data_export/excel/",
    "shape": "X:/SmartArea/python/gis_export/lauspree/survey/shapes/",
    "raster": "X:/SmartArea/python/gis_export/lauspree/survey/raster/",
    "plots": "X:/SmartArea/python/plots/lauspree/",
    "charts": "X:/SmartArea/python/plots/charts/",
    "restriction": "X:/SmartArea/python/gis_export/lauspree/restrictions/",
}

lauspree = CodeComplete(
    filepaths=filepaths_lauspree,
    region="Lausitz-Spreewald",
    short="lauspree",
    crs="EPSG:25833",
    crs_name="ETRS 1989 UTM Zone 33N",
    outpaths=outpaths_lauspree,
)

# lauspree.comparison("wind")

# lauspree.plot(
#     input_data="raster",
#     energy="wind",
#     # restriction="merged",
#     # level="full",
#     # field="Natur- und Artenschutz",
#     # id_nr=69,
#     # match=True,
#     comparison=True,
#     # agreement="merged",
#     plot_wea_zones=False,
#     save=True,
#     language="en",
# )

# ingo.rasterize_shape_restrictions("wind", "1")
# ingo.rasterize_shape_restrictions("wind", "100")
# ingo.agreement("wind", True)
# ingo.agreement_single("wind", "exc")
# ingo.agreement_single("wind", "res")
# ingo.agreement_single("wind", "free")
# ingo.classify_raster_survey("wind")
# ingo.comparison("wind")

# ingo.plot(
#     input_data="raster",
#     energy="wind",
#     # restriction="merged",
#     # level="full",
#     # comparison=True,
#     # match=True,
#     save=True,
#     language="en",
# )

ingo.plot_energy_comparison(
    input_data="shape",
    restriction="merged",
    level="full",
    region_title=False,
    save=True,
)
