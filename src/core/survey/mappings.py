# surveydata_dicts.py

from typing import List
from types import MappingProxyType
import numpy as np


class Attributes:
    COLUMNS: MappingProxyType[str, str] = MappingProxyType(
        {
            "ID": "ID",
            "attribute_1": "stakeholder",
            "attribute_2": "category",
            "attribute_3": "field",
            "attribute_4": "region",
            "attribute_12": "place",
        }
    )


class SurveyQuestions:
    GENERAL: MappingProxyType[str, str] = MappingProxyType(
        {
            "EE1_SQ001": "What is your personal attitude towards the energy transition in Germany?",
            "EE1_SQ002": "What is your personal attitude towards the energy transition in the region?",
            "EE1_SQ003": "To what extent have you been involved with the energy transition in the region?",
            "EE1_SQ004": "How do you think the energy transition will affect the landscape in your immediate neighbourhood?",
            "EE1_SQ005": "How would you assess a change in the landscape in your immediate neighbourhood as a result of the energy transition?",
        }
    )

    SOURCES: MappingProxyType[str, str] = MappingProxyType(
        {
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
    )

    STATEMENTS: MappingProxyType[str, str] = MappingProxyType(
        {
            "EE3_SQ001": "Implementing the energy transition in Germany is a necessity.",
            "EE3_SQ002": "Implementing the energy transition in the region is a necessity.",
            "EE3_SQ003": "I think that the energy transition can be implemented in Germany in line with the government's targets.",
            "EE3_SQ004": "I think that the energy transition can be implemented in the region in line with the government's targets.",
            "EE3_SQ005": "I am willing to accept changes to the landscape in my immediate neighbourhood so that the energy transition can be achieved.",
        }
    )
    EXPANSION: MappingProxyType[str, str] = MappingProxyType(
        {
            "EE4_SQ001": "pace of expansion of renewable energies in the region",
            "EE4_SQ002": "public participation opportunities in the planning of renewable energies in the region",
            "EE4_SQ003": "current allocation and use of space for renewable energies in the region",
        }
    )
    LAW: MappingProxyType[str, str] = MappingProxyType(
        {
            "EE6_SQ001": "How should the legal framework for the planning of renewable energies be organised?"
        }
    )

    SITING: MappingProxyType[str, str] = MappingProxyType(
        {
            "EE7_SQ001": "At what level should the siting of renewable energies be decided?",
            "EE7_SQ002": "Who should be the executing agencies for renewable energy projects?",
        }
    )

    SITING_STATEMENTS: MappingProxyType[str, str] = MappingProxyType(
        {
            "EE8_SQ001": "I think it is right how the siting of renewable energies is currently being organised.",
            "EE8_SQ002": "I have sufficient access to information on the siting process of renewable energies.",
            "EE8_SQ003": "The process of choosing a site for renewable energies is transparent and comprehensible for me.",
        }
    )
    RE_GENERAL: MappingProxyType[str, str] = MappingProxyType(
        {
            "W1_SQ001": "How important is the increased expansion of renewable energy facilities in the region?",
            "W1_SQ002": "To what extent have you been involved with the expansion of renewable energy facilities in the region?",
            "W1_SQ003": "How do you rate the aesthetics of an renewable energy facility?",
            "W1_SQ004": "How do you rate the aesthetics of landscapes in which renewable energy facilities are installed?",
            "PV1_SQ001": "How important is the increased expansion of renewable energy facilities in the region?",
            "PV1_SQ002": "To what extent have you been involved with the expansion of renewable energy facilities in the region?",
            "PV1_SQ003": "How do you rate the aesthetics of an renewable energy facility?",
            "PV1_SQ004": "How do you rate the aesthetics of landscapes in which renewable energy facilities are installed?",
        }
    )
    RE_EXPANSION: MappingProxyType[str, str] = MappingProxyType(
        {
            "W2_SQ001": "pace of expansion of wind/solar in the region",
            "W2_SQ002": "public participation opportunities in the planning of wind/solar in the region",
            "W2_SQ003": "current allocation and use of space for wind/solar in the region",
            "PV2_SQ001": "pace of expansion of wind/solar in the region",
            "PV2_SQ002": "public participation opportunities in the planning of wind/solar in the region",
            "PV2_SQ003": "current allocation and use of space for wind/solar in the region",
        }
    )


class Landscapes:
    LABELS_FULL: MappingProxyType[str, str] = MappingProxyType(
        {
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
    )
    PAIRWISE: MappingProxyType[str, str] = MappingProxyType(
        {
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
    )
    CODES: MappingProxyType[str, str] = MappingProxyType(
        {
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
    )
    CLUSTER_LABELS: MappingProxyType[str, dict[int, str]] = MappingProxyType(
        {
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
    )
    GIS: MappingProxyType[str, str] = MappingProxyType(
        {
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
    )


class SurveySlices:
    SLICES: MappingProxyType[str, np.ndarray] = MappingProxyType(
        {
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
    )


class QuestionOrder:
    WIND: List[str] = [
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

    PV: List[str] = [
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

    ALL: List[str] = [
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
