# -*- coding: utf-8 -*-
"""
Created on Fri Sep 20 14:09:52 2024

@author: gresshlu
"""
from typing import Dict, Union
import locale
from helper import Helper

class Translate(Helper):
    translations: Dict[str, Dict[str, Dict[str, str]]] = {
        'en': {
            'cluster': {
                'ylabel': """mean suitability 
                score of landscape""",
                'xlabel': 'landscape service',
                'ax_title': 'Cluster {cluster_name} (n={n_counts})',
                'legend_1': 'Mean',
                'legend_2': 'Mean wind',
                'legend_3': 'Mean PV',
                'suptitle': """Clusters of stakeholder perspectives (n={samplesize}) on the suitability
                of landscapes for renewable energies in the {region} region"""
            },
            'plot_landscape': {
                'xlabel': 'suitability score of landscape service for renewable energies',
                'title': """Distribution of stakeholder perspectives (n={samplesize}) on the suitability 
                of landscapes for renewable energies in the {region} region"""
            },
            'map': {
                'county': 'County boundaries',
                'exc': 'Excluded areas',
                'wind zones': 'Wind energy suitability zones',
                'wea': 'Wind turbines',
                'colorbar': 'mean suitability score of landscape',
                'legend': 'Legend',
                'aoi': 'Area of interest',
                'cities': 'Cities'
            },
            'map_all': {
                'title': """Stakeholder perspectives (n={samplesize}) on the suitability 
                of landscapes for {energy_name} in the {region} region"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            'map_id': {
                'title': """Stakeholder perspective (ID {id_nr}) on the suitability 
                of landscapes for {energy_name} in the {region} region"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            'map_field': {
                'title': """Perspective of {field_name} (n={n_field}) on the suitability
                of landscapes for {energy_name} in the {region} region"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            'map_category': {
                'title': """Perspective of {category_name} (n={n_category}) on the suitability
                of landscapes for {energy_name} in the {region} region"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            'map_cluster': {
                'title': """Perspective of cluster {cluster_name} (n={n_cluster}) on the suitability 
                of landscapes for {energy_name} in the {region} region"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            'map_restriction': {
                'title': """Restrictions for {energy_name} in the {region} region"""
            }
        },
        'de': {
            'cluster': {
                'ylabel': """mittlerer Eignungswert 
                der Landschaft""",
                'xlabel': 'Landschaftsleistung',
                'ax_title': 'Cluster {cluster_name} (n={n_counts})',
                'legend_1': 'Mittelwert',
                'legend_2': 'Mittelwert Wind',
                'legend_3': 'Mittelwert PV',
                'suptitle': """Cluster der Akteursperspektiven (n={samplesize}) zur Eignung 
                von Landschaften für erneuerbare Energien in der Region {region}"""
            },
            'plot_landscape': {
                'xlabel': 'Eignungswert der Landschaftsleistung für erneuerbare Energien',
                'title': """Häufigkeitsverteilung der Akteursperspektiven (n={samplesize}) zur Eignung
                von Landschaften für erneuerbare Energien in der Region {region}"""
            },
            'map': {
                'county': 'Landkreisgrenzen',
                'exc': 'Ausschlussflächen',
                'wind zones': 'Windenergieeignungsgebiete',
                'wea': 'Windenergieanlagen',
                'colorbar': 'mittlerer Eignungswert der Landschaft',
                'legend': 'Legende',
                'aoi': 'Untersuchungsgebiet',
                'cities': 'Kreisstädte'
            },
            'map_all': {
                'title': """Akteursperspektiven (n={samplesize}) zur Eignung von 
                Landschaften für {energy_name} in der Region {region}"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            'map_id': {
                'title': """Akteursperspektive (ID {id_nr}) zur Eignung von 
                Landschaften für {energy_name} 
                in der Region {region}"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            'map_field': {
                'title': """Perspektive der Gruppe '{field_name}' (n={n_field})
                zur Eignung von Landschaften
                für {energy_name} in der Region {region}"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            'map_category': {
                'title': """Perspektive der Gruppe '{category_name}' (n={n_category})
                zur Eignung von Landschaften
                für {energy_name} in der Region {region}"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            'map_cluster': {
                'title': """Perspektive des Cluster {cluster_name} (n={n_cluster}) zur Eignung von
                Landschaften für {energy_name} in der Region {region}"""
                + "\n(min={minval:0.2f}, max={maxval:0.2f})"
            },
            'map_lq': {
                'title_generic': """Region {region}""",
                'title_lq': """{LQ_Text} in der Region {region}""",
                'title_ls': """{LS_Text} in der Region {region}""",
                'title_shp': """{Area_Text} in der Region {region}"""
            },
            'map_restriction': {
                'title': """Restriktionen für {energy_name} in der Region {region}"""
            }
        }
    }
    
    translations_field: Dict[str, str] = {
        'Bürgerinitiative': "citizens' initiative",
        'Wirtschaftsverband': 'trade association',
        'Bürgermeister': 'mayors',
        'Wasserwirtschaft': 'water management',
        'Natur- und Artenschutz': 'nature and species conservation',
        'Landwirtschaft': 'agriculture',
        'Sportverein': 'sports club',
        'Landschaftspflege': 'landscape conservation',
        'Regionalmanagement': 'regionalmanagement',
        'Umwelt- und Klimaschutz': 'environmental and climate protection',
        'Windenergie': 'wind energy associations',
        'Projektentwicklung': 'project development',
        'Fraktionssprecher Energie': 'spokesman for energy of a parliamentary group',
        'Denkmalschutz': 'monument protection',
        'Tourismus': 'tourism',
        'Agrargenossenschaft': 'agricultural co-operatives',
        'Forstwirtschaft': 'forestry',
        'Wirtschaftsförderung': 'economic promotion',
        'Energieversorgung': 'energy suppliers',
        'Regionalsprecher': 'regional spokesperson',
        'Bauleitplanung': 'land use planning',
        'Energiegenossenschaft': 'energy co-operatives',
        'Energiewirtschaft': 'energy industry',
        'Solarenergie': 'solar energy associations'
    }
    
    translations_category: Dict[str, str] = {
        'Zivilgesellschaft': 'civil society',
        'Interessenvertretung': 'interest groups',
        'Kommunalpolitik': 'local politics',
        'Kommunalverwaltung': 'municipal administration',
        'Landesverwaltung': 'state administration',
        'Landespolitik': 'state politics',
        'Regionalpolitik': 'regional politics',
        'Wirtschaft': 'economy'
    }
    
    translations_landscapes: Dict[str, str] = {
        'provision of space for recreation,\ntourism, and leisure': 'Bereitstellung von Raum\nfür Erholung, Tourismus und Freizeit',
        'place of aesthetic\nlandscape perception': 'Ort ästhetischer\nLandschaftswahrnehmung',
        'agricultural land use': 'Landwirtschaftliche Nutzung',
        'forestal land use': 'Forstwirtschaftliche Nutzung',
        'extraction of\n(mineral) raw materials': 'Gewinnung von\n(mineralischen) Rohstoffen',
        'provision of mobility\nand infrastructure': 'Bereitstellung von Mobilität\nund Infrastruktur',
        'archive of the cultural history\nand architectural heritage': 'Archiv der Kulturgeschichte\nund des baulichen Erbes',
        'provision of\nsettlement areas': 'Bereitstellung von\nSiedlungsflächen',
        'ecological services': 'Ökologische Leistungen',
        'provision of habitats\nfor animal and plant species': 'Bereitstellung von Lebensräumen\nfür Tier- und Pflanzenarten',
        'regulation of\nthe water cycle': 'Regulierung des\nWasserkreislaufes',
    }
    
    def __init__(self, filepaths: Dict[str, str]):
        super().__init__(filepaths)

    def translate(self, label_set: str, key: str, **kwargs: Union[str, int, float]) -> str:
        """
        Retrieve the translation template and replace placeholders with actual values.
        """
        template = self.translations[self.language][label_set][key]
    
        # Debug: Check the initial kwargs
        # print(f"Initial kwargs: {kwargs}")
    
        # If language is German, use comma as decimal separator
        if self.language == 'de':
            # Keep float values as is and format them normally
            float_kwargs = {}
            for k, v in kwargs.items():
                if isinstance(v, (int, float)):
                    # Store original float values separately for formatting
                    float_kwargs[k] = v
                else:
                    float_kwargs[k] = v
    
            # Debug: Check the float values before formatting
            # print(f"Float kwargs: {float_kwargs}")
    
            # Format using the original template
            formatted_template = template.format(**float_kwargs)
            
            # Replace '.' with ',' in the final formatted string for German
            formatted_template = formatted_template.replace('.', ',')
            
            # Debug: Show the final formatted string
            # print(f"Formatted template: {formatted_template}")
            
            return formatted_template
    
        else:
            # For English or other languages, just format as usual
            return template.format(**kwargs)
        
    def set_language(self, language: str) -> None:
        if language in self.translations:
            self.language = language
            # Optional: Set locale if needed
            if language == 'de':
                try:
                    locale.setlocale(locale.LC_ALL, 'de_DE')
                except locale.Error:
                    print("Locale 'de_DE' not supported on this system.")
            else:
                locale.setlocale(locale.LC_ALL, 'en_US')
        else:
            raise ValueError(f"Language '{language}' is not supported.")
        
ingo = Translate(filepaths=None)
lauspree = Translate(filepaths = None)