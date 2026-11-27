# translations.py

from typing import Dict


def translate(translations, language, label_set, key, **kwargs):
    """Retrieve and format a translated string from the translation dictionary.

    Looks up a translation template from the nested translation dictionary structure and
    formats it with provided keyword arguments. Handles language-specific formatting,
    particularly German number formatting where decimal points are replaced with commas.
    The function navigates a three-level dictionary hierarchy (language → label_set → key)
    to retrieve the appropriate translation string or list. This centralized translation
    mechanism supports internationalization (i18n) for plot labels, map titles, and UI text
    across the application.

    Parameters
    ----------
    translations : dict
        Nested dictionary containing all translations organized by language, label set,
        and key. Structure: translations[language][label_set][key] → str or list.
        Typically uses the module-level `translations` dictionary containing "en" and
        "de" language codes.
    language : str
        Two-letter language code specifying the target language. Must be a valid top-level
        key in the translations dictionary (e.g., "en" for English, "de" for German).
    label_set : str
        Category or context identifier for grouping related translations. Examples include
        "map_mean", "cluster_plot", "legend_restriction", "energy_name". Must be a valid
        second-level key under the specified language.
    key : str
        Specific translation identifier within the label set. Examples include "title_single",
        "ylabel", "legend_1", "wind". Must be a valid third-level key under the specified
        label_set.
    **kwargs : dict, optional
        Keyword arguments for string formatting using Python's str.format() syntax. Variable
        names in kwargs should match placeholders in the translation template (e.g., {region},
        {energy_name}, {samplesize}). Used to inject dynamic values into translation strings.

    Returns
    -------
    str or list
        The translated and formatted string, or a list of translated items if the template
        is a list. For German language ("de"), returns strings with decimal points converted
        to commas (e.g., "3.14" → "3,14"). For other languages, returns the formatted string
        with standard English number formatting.

    Notes
    -----
    The function assumes the translation key path exists; KeyError will be raised if
    any level of the nested dictionary lookup fails.
    """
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


translations: dict = {
    "en": {
        "figure": {"fig_title": "Figure"},
        "energy_name": {"wind": "wind energy", "pv": "photovoltaic energy"},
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
            "texc": "Technical exclusions",
            "wind zones": "Designated wind areas",
            "wea": "Wind turbines",
            "colorbar": "mean suitability of landscape",
            "colorbar_ticks_high_low": ["low", "high"],
            "colorbar_agreement": "Degree of agreement",
            "landscape": "Landscape",
            "category": "Category",
            "field": "Field",
            "double_title_prefix_region": "{region} - {energy_name}",
            "double_title_prefix_energy": "{energy_name}",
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
        "map_mean": {
            "title_single": "Stakeholder perspectives (N = {samplesize}) on the suitability\nof landscapes for {energy_name}\nin the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "title_double": " (N = {samplesize})",
        },
        "map_landscape": {
            "title_single": "Stakeholder perspectives (N = {samplesize})\non the suitability of landscape '{landscape_name}' for {energy_name}\nin the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "title_double": "\n{landscape_name}",
        },
        "map_id_nr": {
            "title_single": "Stakeholder perspective (ID {id_nr})\non the suitability of landscapes for {energy_name}\nin the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "title_double": "\nID: {id_nr}",
        },
        "map_field": {
            "title_single": "Perspective of '{field_name}' (n = {n_field})\non the suitability of landscapes for {energy_name}\nin the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "title_double": "\n{field_name} (n={n_field})",
        },
        "map_category": {
            "title_single": "Perspective of {category_name} (n = {n_category})\non the suitability of landscapes for {energy_name}\nin the {region} region \n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "title_double": "\n{category_name} (n={n_category})",
        },
        "map_cluster": {
            "title_single": "Perspective of cluster {cluster_name} (n = {n_cluster})\non the suitability of landscapes for {energy_name}\n in the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "title_double": "\nCluster: {cluster_name} (n={n_cluster})",
        },
        "map_agreement_merged": {
            "title_single": "Degree of agreement between stakeholder perspectives (N = {samplesize})\nand the planning law for {energy_name}\nin the {region} region",
            "tick_labels": ["Excluded", "Restricted", "Free"],
        },
        "map_agreement_exc": {
            "title_single": "Degree of agreement between stakeholder perspectives (N = {samplesize})\nand the planning law category of excluded areas\nfor {energy_name} in the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "tick_labels": ["High", "Medium", "Low"],
        },
        "map_agreement_res": {
            "title_single": "Degree of agreement between stakeholder perspectives (N = {samplesize})\nand the planning law category of restricted areas\nfor {energy_name} in the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "tick_labels": ["Low", "High", "Low"],
        },
        "map_agreement_free": {
            "title_single": "Degree of agreement between stakeholder perspectives (N = {samplesize})\nand the planning law category of potentially restriction-free areas\nfor {energy_name} in the {region} region\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "tick_labels": ["Low", "Medium", "High"],
        },
        "map_match": {
            "title_single": "Comparison of stakeholder perspectives (N = {samplesize})\nwith the planning law for {energy_name}\nin the {region} region",
            "tick_labels": ["No match", "Match"],
        },
        "map_comparison": {
            "title_single": "Categorical comparison of planning law and\nstakeholder perspectives (N = {samplesize})\n for {energy_name} in the {region} region",
            "colorbar_label": "Compared categories for {energy_name}",
            "title_double": "Comparison of planning law and stakeholder perspectives (N = {samplesize})\n in the {region} region",
            "matrix_title": "Legend",
            "matrix_row_header": "Planning",
            "matrix_column_header": "Stakeholders",
            "matrix_categories": ["free", "restricted", "excluded"],
            "matrix_notes": [
                "* White areas are not included in the corresponding subview.",
                "** The number below each color shows the number of cells\nin that category.",
            ],
            "title_triple_full": "Categorical comparison between planning law and\nstakeholder perspectives for {energy_name}\nin the {region} region",
            "title_triple_match": "Agreement between planning law and\nstakeholder perspectives for {energy_name}\nin the {region} region*",
            "title_triple_nomatch": "Difference between planning law and\nstakeholder perspectives for {energy_name}\nin the {region} region*",
        },
        "map_restriction_exc": {
            "title_single": "Exclusion areas for {energy_name} in the {region} region ({level})",
        },
        "map_restriction_res": {
            "title_single": "Restricted areas for {energy_name} in the {region} region ({level})",
        },
        "map_restriction_free": {
            "title_single": "Potentially free areas for {energy_name} in the {region} region ({level})",
        },
        "map_restriction_merged": {
            "title_single": "Spatial planning corridor for\n{energy_name} in the {region} region",
            "title_double": "",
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
        "energy_name": {"wind": "Windenergie", "pv": "Freiflächenphotovoltaik"},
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
            "colorbar": "mittlerer Eignungswert der Landschaft",
            "colorbar_ticks_high_low": ["Niedrig", "Hoch"],
            "colorbar_agreement": "Grad der Übereinstimmung",
            "landscape": "Landschaft",
            "category": "Kategorie",
            "field": "Feld",
            "double_title_prefix_region": "{region} - {energy_name}",
            "double_title_prefix_energy": "{energy_name}",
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
        "map_mean": {
            "title_single": "Akteursperspektiven (N = {samplesize})\nzur Eignung von Landschaften für {energy_name}\n in der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "title_double": " (N = {samplesize})",
        },
        "map_landscape": {
            "title_single": "Akteursperspektiven (N = {samplesize}) zur Eignung von Landschaft '{landscape_name}' für {energy_name} in der Region {region}",
            "" + "\n(min = {minval:0.2f}, max = {maxval:0.2f})"
            "title_double": "\n{landscape_name}",
        },
        "map_id_nr": {
            "title_single": "Akteursperspektive (ID {id_nr})\nzur Eignung von Landschaften für {energy_name}\nin der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "title_double": "\nID: {id_nr}",
        },
        "map_field": {
            "title_single": "Perspektive der Gruppe '{field_name}' (n = {n_field})\nzur Eignung von Landschaften für {energy_name}\nin der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "title_double": "\n{field_name} (n={n_field})",
        },
        "map_category": {
            "title_single": "Perspektive der Gruppe '{category_name}' (n = {n_category})\nzur Eignung von Landschaften für {energy_name} in der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "title_double": "\n{category_name} (n={n_category})",
        },
        "map_cluster": {
            "title_single": "Perspektive des Cluster {cluster_name} (n = {n_cluster})\nzur Eignung von Landschaften für {energy_name}\nin der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "title_double": "\nCluster: {cluster_name} (n={n_cluster})",
        },
        "map_agreement_merged": {
            "title_single": "Grad der Übereinstimmung zwischen den Akteursperspektiven (N = {samplesize})\nund dem Planungsrecht für {energy_name}\nin der Region {region}",
            "tick_labels": ["Ausschluss", "Restriktion", "Frei"],
        },
        "map_agreement_exc": {
            "title_single": "Grad der Übereinstimmung zwischen den Akteursperspektiven (N = {samplesize})\nund der planungsrechtlichen Kategorie der Ausschlussgebiete\n für {energy_name} in der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "tick_labels": ["Hoch", "Mittel", "Niedrig"],
        },
        "map_agreement_res": {
            "title_single": "Grad der Übereinstimmung zwischen den Akteursperspektiven (N = {samplesize})\nund der planungsrechtlichen Kategorie der Restriktionsgebiete\nfür {energy_name} in der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "tick_labels": ["Niedrig", "Hoch", "Niedrig"],
        },
        "map_agreement_free": {
            "title_single": "Grad der Übereinstimmung der Akteursperspektiven (N = {samplesize})\nund der planungsrechtlichen Kategorie der\npotenziell restriktionsfreien Gebiete für {energy_name}\nin der Region {region}\n(min = {minval:0.2f}, max = {maxval:0.2f})",
            "tick_labels": ["Niedrig", "Mittel", "Hoch"],
        },
        "map_match": {
            "title_single": "Vergleich der Akteursperspektiven (N = {samplesize})\nmit dem Planungsrecht für {energy_name}\nin der Region {region}",
            "tick_labels": ["keine Übereinstimmung", "Übereinstimmung"],
        },
        "map_comparison": {
            "title_single": "Kategorieller Vergleich der Akteursperspektiven (N = {samplesize})\nmit dem Planungsrecht für {energy_name}\n in der Region {region}",
            "colorbar_label": "Verglichene Kategorien für {energy_name}",
            "title_double": "Vergleich der Akteursperspektiven und des Planungsrechts (N = {samplesize})\n in der Region {region}",
            "matrix_title": "Farbcodierung der Kategorien**",
            "matrix_row_header": "formales Planungsrecht",
            "matrix_column_header": "Akteursperspektiven",
            "matrix_categories": ["Frei", "Restriktion", "Ausschluss"],
            "matrix_notes": [
                "* Weiße Flächen sind in der jeweiligen Teilansicht nicht enthalten.",
                "** Die Zahl unter jeder Farbe gibt die Anzahl der Zellen\ndieser Kategorie an.",
            ],
            "title_triple_full": "Kategorieller Vergleich zwischen Planungsrecht und\nAkteursperspektiven für {energy_name}\nin der Region {region}",
            "title_triple_match": "Übereinstimmung von Planungsrecht und\nAkteursperspektiven für {energy_name}\nin der Region {region}*",
            "title_triple_nomatch": "Differenz zwischen Planungsrecht und\nAkteursperspektiven für {energy_name}\nin der Region {region}*",
        },
        "map_restriction_exc": {
            "title_single": "Ausschlussgebiete für {energy_name} in der Region {region} ({level})",
        },
        "map_restriction_res": {
            "title_single": "Restriktionsgebiete für {energy_name} in der Region {region} ({level})",
        },
        "map_restriction_free": {
            "title_single": "Potenziell restriktionsfreie Gebiete für {energy_name} in der Region {region} ({level})",
        },
        "map_restriction_merged": {
            "title_single": "Räumlicher Handlungskorridor für {energy_name} in der Region {region}",
            "title_double": "",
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

translations["en"]["energy_name"]
