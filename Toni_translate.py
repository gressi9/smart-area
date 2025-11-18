# -*- coding: utf-8 -*-
"""
Created on Fri Sep 20 14:09:52 2024

@author: gresshlu
"""
from typing import Dict, Union
import locale
from helper import Helper


def translate(translations, language, label_set, key, **kwargs):
    template = translations[language][label_set][key]
    if isinstance(template, list):
        return template
    if language == "de":
        float_kwargs = {k: v for k, v in kwargs.items()}
        formatted_template = template.format(**float_kwargs)
        formatted_template = formatted_template.replace(".", ",")
        return formatted_template
    else:
        return template.format(**kwargs)


translations: Dict[str, Dict[str, Dict[str, str]]] = {
    "en": {
        "cluster": {
            "ylabel": """mean suitability 
            score of landscape""",
            "xlabel": "landscape service",
            "ax_title": "Cluster {cluster_name} (n={n_counts})",
            "legend_1": "Mean",
            "legend_2": "Mean wind",
            "legend_3": "Mean PV",
            "suptitle": """Clusters of stakeholder perspectives (n={samplesize}) on the suitability
            of landscapes for renewable energies in the {region} region""",
        },
        "plot_landscape": {
            "xlabel": "suitability score of landscape service for renewable energies",
            "title": """Distribution of stakeholder perspectives (n={samplesize}) on the suitability 
            of landscapes for renewable energies in the {region} region""",
        },
        "map": {
            "county": "County boundaries",
            "exc": "Excluded areas",
            "wind zones": "Wind energy suitability zones",
            "wea": "Wind turbines",
            "colorbar": "mean suitability score of landscape",
            "legend": "Legend",
            "aoi": "Area of interest",
            "cities": "Cities",
        },
    },
    "de": {
        "map": {
            "county": "Landkreisgrenzen",
            "exc": "Ausschlussflächen",
            "wind zones": "Windenergieeignungsgebiete",
            "wea": "Windenergieanlagen",
            "legend": "Legende",
            "aoi": "Untersuchungsgebiet",
            "cities": "Kreisstädte",
        },
        "map_restriction": {
            "title": """Restriktionen für {energy_name} in der Region {region}""",
            "excluded": """Ausschlussgebiete""",
            "restricted": """Restriktionsgebiete""",
            "potentially free": """Restriktionsfreie Gebiete""",
        },
        "map_raster": {
            "title_gen": """Überlagerung von Flächenfunktionen in der Region {region}""",
            "title_res": """Überlagerung von Restriktionsflächen für {energy_name} in der Region {region}""",
            "colorbar": {
                "general": "Anzahl sich überlagernder Flächenfunktionen",
                "restriction": "Anzahl sich überlagernder Restriktionsflächen",
            },
        },
        "map_lq": {
            "title_generic": """Region {region}""",
            "title_lq": """{LQ_Text} in der Region {region}""",
            "title_ls": """{LS_Text} in der Region {region}""",
            "title_shp": """{AC_Text} in der Region {region}""",
        },
    },
}
