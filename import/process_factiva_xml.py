#!/usr/bin/env python3
"""
Process Factiva XML location files and consolidate to CSV.
"""
import argparse
import csv
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict


def parse_factiva_xml(xml_file: Path) -> List[Dict[str, str]]:
    """Parse Factiva XML file and extract location data."""
    locations = []

    try:
        tree = ET.parse(xml_file)
        root = tree.getroot()

        for symdoc in root.findall('.//SymDoc'):
            location_elem = symdoc.find('.//Location')
            if location_elem is None:
                continue

            location_data = {}

            location_data['fcode'] = location_elem.get('fcode', '')
            location_data['code_status'] = location_elem.get('codeStatus', '')
            location_data['start_date'] = location_elem.get('startDate', '')
            location_data['end_date'] = location_elem.get('endDate', '')
            location_data['visible'] = location_elem.get('visible', '')

            accession_no = symdoc.find('.//AccessionNo')
            location_data['accession_no'] = accession_no.get('fid') if accession_no is not None else ''

            descriptors = []
            for desc in location_elem.findall('Descriptor'):
                lang = desc.get('lang', 'default')
                text = desc.text or ''
                descriptors.append(f"{lang}:{text}")
            location_data['descriptors'] = ' | '.join(descriptors)

            aliases = []
            for alias in location_elem.findall('Alias'):
                lang = alias.get('lang', 'default')
                text = alias.text or ''
                aliases.append(f"{lang}:{text}")
            location_data['aliases'] = ' | '.join(aliases)

            descriptions = []
            for desc in location_elem.findall('Description'):
                lang = desc.get('lang', 'default')
                text = desc.text or ''
                descriptions.append(f"{lang}:{text}")
            location_data['descriptions'] = ' | '.join(descriptions)

            parent = location_elem.find('Parent')
            location_data['parent_fcode'] = parent.get('fcode', '') if parent is not None else ''

            location_data['file_source'] = xml_file.name

            locations.append(location_data)

    except ET.ParseError as e:
        print(f"Error parsing {xml_file}: {e}")

    return locations


def consolidate_to_csv(locations: List[Dict[str, str]], output_path: Path):
    """Write consolidated location data to CSV."""
    if not locations:
        print("No locations to write")
        return

    fieldnames = [
        'fcode',
        'code_status',
        'start_date',
        'end_date',
        'visible',
        'accession_no',
        'descriptors',
        'aliases',
        'descriptions',
        'parent_fcode',
        'file_source'
    ]

    print(f"Writing {len(locations)} locations to {output_path}")
    with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(locations)

    print(f"Successfully wrote {len(locations)} locations to CSV")


def main():
    parser = argparse.ArgumentParser(
        description='Process Factiva XML location files to CSV'
    )
    parser.add_argument(
        '--input-dir',
        type=Path,
        default=Path('import/data'),
        help='Directory containing XML files (default: import/data)'
    )
    parser.add_argument(
        '--output',
        type=Path,
        default=Path('import/data/factiva_locations.csv'),
        help='Output CSV file path (default: import/data/factiva_locations.csv)'
    )

    args = parser.parse_args()

    if not args.input_dir.exists():
        print(f"Error: Input directory {args.input_dir} not found")
        return 1

    xml_files = list(args.input_dir.glob('F_*'))
    if not xml_files:
        xml_files = list(args.input_dir.glob('*.xml'))

    if not xml_files:
        print(f"No XML files found in {args.input_dir}")
        return 1

    print(f"Found {len(xml_files)} files to process")

    all_locations = []
    for xml_file in xml_files:
        locations = parse_factiva_xml(xml_file)
        all_locations.extend(locations)
        print(f"Extracted {len(locations)} locations from {xml_file.name}")

    consolidate_to_csv(all_locations, args.output)
    print(f"\nCSV file saved to: {args.output}")

    return 0


if __name__ == '__main__':
    exit(main())
