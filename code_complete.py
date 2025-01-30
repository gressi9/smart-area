# -*- coding: utf-8 -*-
"""
Created on Thu Jan 23 14:48:52 2025

@author: gresshlu
"""

import glob
import locale
import time
from typing import Dict, List, Optional, Union

import pandas as pd
import numpy as np
import geopandas as gpd

from helper import Helper


class CodeComplete(Helper):

    def __init__(
        self,
        filepaths: Dict[str, str],
        region: str,
        short: str,
        crs: str,
        outpaths: Dict[str, str],
        slices: Optional[Dict[str, np.ndarray]] = None,
    ):
        super().__init__()
        self.filepaths = filepaths  # Filepaths for the region
        self.region = region  # Full name of the region
        self.short = short  # Short name for the region
        self.crs = crs  # Coordinate Reference System
        self.outpaths = outpaths  # Output filepaths for the region
        self.slices = slices or self.slices  # Slices for the region

        # Load the Excel data once in the constructor and fill the columns
        self.lq_df = self.read_xlsx()
        self.fill_columns()  # fills empty rows with the previous row's values

        # Initialize lists for valid inputs once
        self.valid_ls = [*self.lq_df["LS_TEXT"].unique()]
        self.valid_lq = [*self.lq_df["LQ_TEXT"].unique()]
        self.valid_ac = [*self.lq_df["AREA_CODE"].unique()]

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

    ###CLASS VARIABLES###

    dpi: int = 1200
    energy: List[str] = ["wind", "pv"]

    ###TRANSLATE###

    translations: Dict[str, Dict[str, Dict[str, str]]] = {
        "en": {
            "cluster": {
                "ylabel": "mean suitability of landscape",
                "xlabel": "landscape service",
                "ax_title": "Cluster {cluster_name} (n={n_counts})",
                "legend_1": "Group mean",
                "legend_2": "Wind mean",
                "legend_3": "PV mean",
                "suptitle": "{region} region",
            },
            "plot_landscape": {
                "xlabel": "suitability score of landscape service for renewable energies",
                "title": """Distribution of stakeholder perspectives (n={samplesize}) on the suitability 
                of landscapes for renewable energies in the {region} region""",
            },
            "map": {
                "county": "County boundaries",
                "exc": "Excluded areas",
                "wind zones": "Designated wind areas",
                "wea": "Wind turbines",
                "colorbar": "mean suitability of landscape",
            },
            "map_all": {
                "title": """Stakeholder perspectives (n={samplesize}) on the suitability\nof landscapes for {energy_name}\nin the {region} region"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            "map_id": {
                "title": """Stakeholder perspective (ID {id_nr}) on the suitability 
                of landscapes for {energy_name} in the {region} region"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            "map_field": {
                "title": """Perspective of {field_name} (n={n_field}) on the suitability
                of landscapes for {energy_name} in the {region} region"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            "map_category": {
                "title": """Perspective of {category_name} (n={n_category}) on the suitability
                of landscapes for {energy_name} in the {region} region"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            "map_cluster": {
                "title": """Perspective of cluster {cluster_name} (n={n_cluster}) on the suitability 
                of landscapes for {energy_name} in the {region} region"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            "map_restriction": {
                "title": """Restrictions for {energy_name} in the {region} region"""
            },
        },
        "de": {
            "cluster": {
                "ylabel": """mittlerer Eignungswert 
                der Landschaft""",
                "xlabel": "Landschaftsleistung",
                "ax_title": "Cluster {cluster_name} (n={n_counts})",
                "legend_1": "Mittelwert",
                "legend_2": "Mittelwert Wind",
                "legend_3": "Mittelwert PV",
                "suptitle": """Cluster der Akteursperspektiven (n={samplesize}) zur Eignung 
                von Landschaften für erneuerbare Energien in der Region {region}""",
            },
            "plot_landscape": {
                "xlabel": "Eignungswert der Landschaftsleistung für erneuerbare Energien",
                "title": """Häufigkeitsverteilung der Akteursperspektiven (n={samplesize}) zur Eignung
                von Landschaften für erneuerbare Energien in der Region {region}""",
            },
            "map": {
                "county": "Landkreisgrenzen",
                "exc": "Ausschlussflächen",
                "wind zones": "Windenergieeignungsgebiete",
                "wea": "Windenergieanlagen",
                "colorbar": "mittlerer Eignungswert der Landschaft",
            },
            "map_all": {
                "title": """Akteursperspektiven (n={samplesize}) zur Eignung von 
                Landschaften für {energy_name} in der Region {region}"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            "map_id": {
                "title": """Akteursperspektive (ID {id_nr}) zur Eignung von 
                Landschaften für {energy_name} 
                in der Region {region}"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            "map_field": {
                "title": """Perspektive der Gruppe '{field_name}' (n={n_field})
                zur Eignung von Landschaften
                für {energy_name} in der Region {region}"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            "map_category": {
                "title": """Perspektive der Gruppe '{category_name}' (n={n_category})
                zur Eignung von Landschaften
                für {energy_name} in der Region {region}"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            "map_cluster": {
                "title": """Perspektive des Cluster {cluster_name} (n={n_cluster}) zur Eignung von
                Landschaften für {energy_name} in der Region {region}"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            "map_lq": {"title": """Landschaftsleistungen der Region {region}"""},
            "map_restriction": {
                "title": """Restriktionen für {energy_name} in der Region {region}"""
            },
        },
    }
    translations_field: Dict[str, str] = {
        "Bürgerinitiative": "citizens' initiative",
        "Wirtschaftsverband": "industry body",
        "Bürgermeister": "mayors",
        "Wasserwirtschaft": "water management",
        "Natur- und Artenschutz": "nature and species conservation",
        "Landwirtschaft": "agriculture",
        "Sportverein": "sports club",
        "Landschaftspflege": "landscape conservation",
        "Regionalmanagement": "regionalmanagement",
        "Umwelt- und Klimaschutz": "environmental and climate protection",
        "Windenergie": "wind energy associations",
        "Projektentwicklung": "project development",
        "Fraktionssprecher Energie": "spokesman for energy of a parliamentary group",
        "Denkmalschutz": "monument protection",
        "Tourismus": "tourism",
        "Agrargenossenschaft": "agricultural co-operatives",
        "Forstwirtschaft": "forestry",
        "Wirtschaftsförderung": "economic promotion",
        "Energieversorgung": "energy suppliers",
        "Regionalsprecher": "regional spokesperson",
        "Bauleitplanung": "land use planning",
        "Energiegenossenschaft": "energy co-operatives",
        "Energiewirtschaft": "energy industry",
        "Solarenergie": "solar energy associations",
    }

    translations_category: Dict[str, str] = {
        "Zivilgesellschaft": "civil society",
        "Interessenvertretung": "interest groups",
        "Kommunalpolitik": "local politics",
        "Kommunalverwaltung": "municipal administration",
        "Landesverwaltung": "state administration",
        "Landespolitik": "state politics",
        "Regionalpolitik": "regional politics",
        "Wirtschaft": "economy",
    }

    translations_landscapes: Dict[str, str] = {
        "provision of space for recreation,\ntourism, and leisure": "Bereitstellung von Raum\nfür Erholung, Tourismus und Freizeit",
        "place of aesthetic\nlandscape perception": "Ort ästhetischer\nLandschaftswahrnehmung",
        "agricultural land use": "Landwirtschaftliche Nutzung",
        "forestal land use": "Forstwirtschaftliche Nutzung",
        "extraction of\n(mineral) raw materials": "Gewinnung von\n(mineralischen) Rohstoffen",
        "provision of mobility\nand infrastructure": "Bereitstellung von Mobilität\nund Infrastruktur",
        "archive of the cultural history\nand architectural heritage": "Archiv der Kulturgeschichte\nund des baulichen Erbes",
        "provision of\nsettlement areas": "Bereitstellung von\nSiedlungsflächen",
        "ecological services": "Ökologische Leistungen",
        "provision of habitats\nfor animal and plant species": "Bereitstellung von Lebensräumen\nfür Tier- und Pflanzenarten",
        "regulation of\nthe water cycle": "Regulierung des\nWasserkreislaufes",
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
        "W4_SQ002": "FOR_wind",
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
        "PV4_SQ002": "FOR_pv",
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

    ###METHODS###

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
                if not self.overwrite_check(save_fn, silent, overwrite):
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
            if not self.overwrite_check(save_fn, silent, overwrite):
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
    ) -> None:
        save_fn = f"{self.outpaths['full']}LQ.shp"
        title = f"LQ for {self.region}"
        if not self.overwrite_check(save_fn, silent, overwrite):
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
    ) -> None:
        start_time = time.perf_counter()
        self.create_ls(
            shapes_to_create=None,
            save=save,
            plotter=plotter,
            silent=silent,
            overwrite=overwrite,
        )
        self.create_lq(
            shapes_to_create=None,
            save=save,
            plotter=plotter,
            silent=silent,
            overwrite=overwrite,
        )
        self.create_full_lq(
            save,
            plotter,
            silent,
            overwrite,
        )
        end_time = time.perf_counter()
        print(f"{self.short} completed in: {end_time - start_time:0.2f}s")

    ###DATA ANALYSIS###

    valid_columns: List[str] = [k for k in attributes_dict.values() if "ID" not in k]


filepaths_ingo = {
    "lq_table": "X:/SmartArea/Tabellen/LQ_ingo.xlsx",
    "shapes": "X:/SmartArea/Shapes/lauspree/*.shp",
}

outpaths_ingo = {
    "lq": "X:/SmartArea/python/gis_export/ingo/lq/shapes_lq/",
    "ls": "X:/SmartArea/python/gis_export/ingo/lq/shapes_ls/",
    "full": "X:/SmartArea/python/gis_export/ingo/lq/",
}

ingo = CodeComplete(
    filepaths=filepaths_ingo,
    region="Ingolstadt",
    short="ingo",
    crs="EPSG:25832",
    outpaths=outpaths_ingo,
)

filepaths_lauspree = {
    "lq_table": "X:/SmartArea/Tabellen/LQ_lauspree.xlsx",
    "shapes": "X:/SmartArea/Shapes/lauspree/*.shp",
}

outpaths_lauspree = {
    "lq": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_lq/",
    "ls": "X:/SmartArea/python/gis_export/lauspree/lq/shapes_ls/",
    "full": "X:/SmartArea/python/gis_export/lauspree/lq/",
}

lauspree = CodeComplete(
    filepaths=filepaths_lauspree,
    region="Lausitz-Spreewald",
    short="lauspree",
    crs="EPSG:25833",
    outpaths=outpaths_lauspree,
)

ingo.create_all(save=True, plotter=False, silent=True, overwrite=False)
