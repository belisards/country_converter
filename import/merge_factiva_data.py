#!/usr/bin/env python3
"""
Merge Factiva national entities with country_data.tsv
"""
import csv
from pathlib import Path
from typing import Dict, Optional


def load_factiva_national_entities() -> Dict[str, Dict]:
    """Load Factiva national entities and index by English name."""
    factiva_data = {}

    with open('import/data/factiva_national_only.csv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            descriptors = {}
            for desc in row['descriptors'].split(' | '):
                if ':' in desc:
                    lang, text = desc.split(':', 1)
                    descriptors[lang] = text.strip()

            en_name = descriptors.get('en', descriptors.get('default', '')).strip().lower()

            if en_name:
                factiva_data[en_name] = {
                    'fcode': row['fcode'],
                    'descriptors': descriptors,
                    'aliases': row['aliases'],
                    'parent_fcode': row['parent_fcode']
                }

    return factiva_data


def normalize_name(name: str) -> str:
    """Normalize country name for matching."""
    return name.lower().strip()


def find_factiva_match(country_name: str, factiva_data: Dict, country_row: Dict = None) -> Optional[str]:
    """Find Factiva fcode for a given country name."""
    normalized = normalize_name(country_name)

    special_mappings = {
        'türkiye': 'turkey',
        'republic of türkiye': 'turkey',
        'réunion': 'reunion',
        'vatican': 'vatican city',
        'vatican city state': 'vatican city',
        'saint-martin': 'saint martin',
        'st. barths': 'saint barthelemy',
        'st. lucia': 'saint lucia',
        'tanganjika': 'tanzania',
        'zanzibar': 'tanzania'
    }

    territory_mappings = {
        'åland islands': 'finland'
    }

    if normalized in territory_mappings:
        normalized = territory_mappings[normalized]

    if normalized in special_mappings:
        normalized = special_mappings[normalized]

    if normalized in factiva_data:
        return factiva_data[normalized]['fcode']

    check_names = [normalized]
    if country_row:
        if country_row.get('name_official'):
            official = normalize_name(country_row['name_official'])
            if official in special_mappings:
                check_names.append(special_mappings[official])
            else:
                check_names.append(official)

    for check_name in check_names:
        if check_name in factiva_data:
            return factiva_data[check_name]['fcode']

    for factiva_name, data in factiva_data.items():
        for check_name in check_names:
            if check_name in factiva_name or factiva_name in check_name:
                return data['fcode']

        aliases = data['aliases']
        if aliases:
            for alias in aliases.split(' | '):
                if ':' in alias:
                    _, alias_text = alias.split(':', 1)
                    alias_normalized = normalize_name(alias_text)
                    for check_name in check_names:
                        if check_name == alias_normalized or check_name in alias_normalized or alias_normalized in check_name:
                            return data['fcode']

    return None


def merge_data():
    """Merge Factiva data with country_data.tsv."""
    factiva_data = load_factiva_national_entities()

    print(f"Loaded {len(factiva_data)} Factiva national entities")

    input_file = Path('country_converter/country_data.tsv')
    output_file = Path('country_converter/country_data_with_factiva.tsv')

    matched_count = 0
    unmatched_countries = []

    with open(input_file, 'r', encoding='utf-8') as infile:
        reader = csv.DictReader(infile, delimiter='\t')
        fieldnames = reader.fieldnames + ['Factiva']

        rows = []
        for row in reader:
            country_name = row['name_short']

            fcode = find_factiva_match(country_name, factiva_data, row)

            if fcode:
                matched_count += 1
                row['Factiva'] = fcode
            else:
                row['Factiva'] = ''
                unmatched_countries.append(country_name)

            rows.append(row)

    with open(output_file, 'w', newline='', encoding='utf-8') as outfile:
        writer = csv.DictWriter(outfile, fieldnames=fieldnames, delimiter='\t')
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nMerge complete!")
    print(f"Matched: {matched_count} countries")
    print(f"Unmatched: {len(unmatched_countries)} countries")
    print(f"\nOutput saved to: {output_file}")

    if unmatched_countries:
        print("\n--- Unmatched Countries (sample) ---")
        for country in unmatched_countries[:20]:
            print(f"  - {country}")

    print("\n--- Sample Matched Records ---")
    with open(output_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter='\t')
        count = 0
        for row in reader:
            if row['Factiva']:
                print(f"  {row['name_short']:30} -> {row['Factiva']:10} (ISO3: {row['ISO3']})")
                count += 1
                if count >= 15:
                    break


if __name__ == '__main__':
    merge_data()
