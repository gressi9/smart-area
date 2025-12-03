# translations.py

from typing import Dict, List, Union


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


translations: Dict[str, Dict[str, Dict[str, Union[str, List[str]]]]] = {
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
            "region": "{region} region",
            "county": "County boundaries",
            "texc": "Technical exclusion",
            "wind zones": "Designated wind areas",
            "wea": "Wind turbines",
            "colorbar": "mean suitability of landscape",
            "colorbar_ticks_high_low": ["low", "high"],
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
            "region": "Region {region}",
            "county": "Landkreisgrenzen",
            "texc": "Technischer Ausschluss",
            "wind zones": "Windenergieeignungsgebiete",
            "wea": "Windenergieanlagen",
            "colorbar": "Präferenzwert der Landschaft",
            "colorbar_ticks_high_low": ["Niedrig", "Hoch"],
            "colorbar_agreement": "Grad der Übereinstimmung",
            "landscape": "Landschaft",
            "category": "Kategorie",
            "field": "Feld",
        },
        "legend_restriction": {
            "exc": "Ausschlussgebiete",
            "res": "Restriktionsgebiete",
            "free": "Potenziell\nrestriktionsfreie Gebiete",
        },
        "legend_restriction_single": {
            "exc": "Ausschlussgebiete",
            "res": "Restriktionsgebiete",
            "free": "Potenziell\nrestriktionsfreie Gebiete",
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
            "title": "Potenziell restriktionsfreie Gebiete für {energy_name} in der Region {region} ({level})",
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
        "map_lq": {
            "title_generic": """Region {region}""",
            "title_lq": """{LQ_Text} in der Region {region}""",
            "title_ls": """{LS_Text} in der Region {region}""",
            "title_shp": """{AC_Text} in der Region {region}""",
        },
        "map": {
            "county": "Landkreisgrenzen",
            "exc": "Ausschlussflächen",
            "wind zones": "Windenergieeignungsgebiete",
            "wea": "Windenergieanlagen",
            "legend": "Legende",
            "aoi": "Untersuchungsgebiet",
            "cities": "Kreisstädte",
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
