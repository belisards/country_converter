#!/usr/bin/env python3
"""
Analyze unique identifiers between Factiva locations and country_data.tsv
"""
import csv
from pathlib import Path
from collections import defaultdict


def load_factiva_data():
    """Load Factiva locations data."""
    factiva_data = []
    with open('import/data/factiva_locations.csv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            descriptors = {}
            for desc in row['descriptors'].split(' | '):
                if ':' in desc:
                    lang, text = desc.split(':', 1)
                    descriptors[lang] = text

            row['descriptors_dict'] = descriptors
            factiva_data.append(row)

    return factiva_data


def load_country_data():
    """Load country_data.tsv."""
    country_data = []
    with open('country_converter/country_data.tsv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter='\t')
        for row in reader:
            country_data.append(row)

    return country_data


def find_matches():
    """Find potential matches between Factiva and country data."""
    factiva = load_factiva_data()
    countries = load_country_data()

    matches = []
    no_match = []

    country_names = {}
    for country in countries:
        name_short = country['name_short'].lower()
        name_official = country['name_official'].lower()
        country_names[name_short] = country
        country_names[name_official] = country

    print(f"Loaded {len(factiva)} Factiva locations")
    print(f"Loaded {len(countries)} countries from country_data.tsv")
    print(f"\nAnalyzing matches...\n")

    for loc in factiva:
        en_descriptor = loc['descriptors_dict'].get('en', loc['descriptors_dict'].get('default', ''))

        if not en_descriptor:
            continue

        en_lower = en_descriptor.lower()

        if en_lower in country_names:
            matches.append({
                'fcode': loc['fcode'],
                'factiva_name': en_descriptor,
                'country_name': country_names[en_lower]['name_short'],
                'ISO2': country_names[en_lower]['ISO2'],
                'ISO3': country_names[en_lower]['ISO3'],
                'match_type': 'exact'
            })
        else:
            for cname, cdata in country_names.items():
                if cname in en_lower or en_lower in cname:
                    matches.append({
                        'fcode': loc['fcode'],
                        'factiva_name': en_descriptor,
                        'country_name': cdata['name_short'],
                        'ISO2': cdata['ISO2'],
                        'ISO3': cdata['ISO3'],
                        'match_type': 'partial',
                        'parent_fcode': loc['parent_fcode']
                    })
                    break
            else:
                if loc['visible'] == 'T':
                    no_match.append({
                        'fcode': loc['fcode'],
                        'factiva_name': en_descriptor,
                        'parent_fcode': loc['parent_fcode']
                    })

    print(f"Found {len(matches)} potential matches")
    print(f"No match for {len(no_match)} visible Factiva locations\n")

    print("Sample exact matches:")
    exact_matches = [m for m in matches if m['match_type'] == 'exact']
    for match in exact_matches[:10]:
        print(f"  {match['fcode']:15} -> {match['ISO3']:5} | {match['factiva_name']} = {match['country_name']}")

    print(f"\nTotal exact matches: {len(exact_matches)}")

    print("\n\nSample partial matches:")
    partial_matches = [m for m in matches if m['match_type'] == 'partial']
    for match in partial_matches[:10]:
        print(f"  {match['fcode']:15} -> {match['ISO3']:5} | {match['factiva_name']} ~ {match['country_name']} (parent: {match.get('parent_fcode', 'N/A')})")

    print(f"\nTotal partial matches: {len(partial_matches)}")

    print("\n\nSample locations with no country match:")
    for item in no_match[:20]:
        print(f"  {item['fcode']:15} | {item['factiva_name']:50} (parent: {item['parent_fcode']})")

    print("\n\n=== ANALYSIS ===")
    print(f"Factiva locations appear to include:")
    print(f"  - Countries (exact matches with country_data.tsv)")
    print(f"  - Sub-national regions (cities, states, provinces)")
    print(f"  - Historical/alternative names")
    print(f"\nUnique identifier options:")
    print(f"  1. FCODE: Factiva's unique code (e.g., AARCT, USA)")
    print(f"  2. ISO codes: ISO2/ISO3 (only for country-level matches)")
    print(f"  3. Name matching: Using English descriptors with fuzzy matching")

    with open('import/data/factiva_country_matches.csv', 'w', newline='', encoding='utf-8') as f:
        fieldnames = ['fcode', 'factiva_name', 'country_name', 'ISO2', 'ISO3', 'match_type', 'parent_fcode']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for match in matches:
            writer.writerow({
                'fcode': match['fcode'],
                'factiva_name': match['factiva_name'],
                'country_name': match['country_name'],
                'ISO2': match['ISO2'],
                'ISO3': match['ISO3'],
                'match_type': match['match_type'],
                'parent_fcode': match.get('parent_fcode', '')
            })

    print(f"\nMatches saved to: import/data/factiva_country_matches.csv")


if __name__ == '__main__':
    find_matches()
