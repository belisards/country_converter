#!/usr/bin/env python3
"""
Filter Factiva locations to include only national-level entities.
Exclude subnational entities (cities, states, provinces).
"""
import csv
from pathlib import Path


def load_country_codes():
    """Load ISO country codes from country_data.tsv for reference."""
    country_codes = set()
    country_names = set()

    with open('country_converter/country_data.tsv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter='\t')
        for row in reader:
            if row['ISO3']:
                country_codes.add(row['ISO3'])
            if row['name_short']:
                country_names.add(row['name_short'].lower())

    return country_codes, country_names


def is_national_entity(location, country_names):
    """Determine if a location is a national-level entity."""

    parent = location['parent_fcode']
    fcode = location['fcode']
    visible = location['visible']

    descriptors = {}
    for desc in location['descriptors'].split(' | '):
        if ':' in desc:
            lang, text = desc.split(':', 1)
            descriptors[lang] = text.lower()

    en_name = descriptors.get('en', descriptors.get('default', '')).lower()

    if parent == 'ROOT':
        if any(keyword in en_name for keyword in ['region', 'zone', 'area', 'group']):
            return False
        return True

    regional_parents = [
        'AFRICAZ', 'APACZ', 'ASIAZ', 'AUSNZ', 'BALKZ', 'BRIC',
        'CAMZ', 'CARIBZ', 'CASIAZ', 'CEAFRZ', 'DACH', 'DEVGCOZ', 'DVPCOZ', 'EAFRZ',
        'EASIAZ', 'EECZ', 'EEURZ', 'EURZ', 'GULFSTZ', 'INDSUBZ', 'LAMZ', 'MEASTZ', 'MEDZ',
        'NAFRZ', 'NAMZ', 'NORDZ', 'PACISZ', 'ROOT', 'SAMZ', 'SASIAZ', 'SCANDZ',
        'SEASIAZ', 'SOUAFRZ', 'USAZ', 'WAFRZ', 'WASIAZ', 'WEURZ'
    ]
    if parent in regional_parents:
        return True

    if en_name in country_names:
        return True

    if any(keyword in en_name for keyword in [
        'city', 'province', 'state', 'region', 'prefecture', 'territory',
        'canton', 'department', 'district', 'municipality', 'capital',
        'county', 'oblast', 'governorate', 'emirate'
    ]):
        return False

    if visible == 'F':
        return False

    return False


def filter_national_entities():
    """Filter Factiva locations to national entities only."""

    country_codes, country_names = load_country_codes()

    national_entities = []
    subnational_entities = []

    with open('import/data/factiva_locations.csv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if is_national_entity(row, country_names):
                national_entities.append(row)
            else:
                subnational_entities.append(row)

    print(f"Total locations: {len(national_entities) + len(subnational_entities)}")
    print(f"National entities: {len(national_entities)}")
    print(f"Subnational entities: {len(subnational_entities)}")

    national_output = Path('import/data/factiva_national_only.csv')
    with open(national_output, 'w', newline='', encoding='utf-8') as f:
        fieldnames = [
            'fcode', 'code_status', 'start_date', 'end_date', 'visible',
            'accession_no', 'descriptors', 'aliases', 'descriptions',
            'parent_fcode', 'file_source'
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(national_entities)

    print(f"\nNational entities saved to: {national_output}")

    subnational_output = Path('import/data/factiva_subnational.csv')
    with open(subnational_output, 'w', newline='', encoding='utf-8') as f:
        fieldnames = [
            'fcode', 'code_status', 'start_date', 'end_date', 'visible',
            'accession_no', 'descriptors', 'aliases', 'descriptions',
            'parent_fcode', 'file_source'
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(subnational_entities)

    print(f"Subnational entities saved to: {subnational_output}")

    print("\n--- Sample National Entities ---")
    for i, entity in enumerate(national_entities[:20]):
        descriptors = {}
        for desc in entity['descriptors'].split(' | '):
            if ':' in desc:
                lang, text = desc.split(':', 1)
                descriptors[lang] = text
        en_name = descriptors.get('en', descriptors.get('default', ''))
        print(f"{entity['fcode']:15} | {en_name:40} | parent: {entity['parent_fcode']}")

    print("\n--- Sample Subnational Entities ---")
    for i, entity in enumerate(subnational_entities[:20]):
        descriptors = {}
        for desc in entity['descriptors'].split(' | '):
            if ':' in desc:
                lang, text = desc.split(':', 1)
                descriptors[lang] = text
        en_name = descriptors.get('en', descriptors.get('default', ''))
        print(f"{entity['fcode']:15} | {en_name:40} | parent: {entity['parent_fcode']}")


if __name__ == '__main__':
    filter_national_entities()
