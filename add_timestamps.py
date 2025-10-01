import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime
import os
import shutil

__author__ = "Matt Geiman"
__email__ = "matt@geiman.org"
__license__ = "MIT"

# Helper function to convert a folder ID string into an ISO 8601 timestamp
def extract_iso_datetime(folder_id):
    try:
        # Assumes the folder ID ends in a string like "MM/DD/YYYY HH:MM:SS AM/PM"
        parts = folder_id.split(" - ")
        dt = datetime.strptime(parts[-1], "%m/%d/%Y %I:%M:%S %p")
        return dt.isoformat() + "Z"  # Convert to ISO 8601 format with Zulu suffix
    except Exception:
        return None  # If parsing fails, return None

# Main function to process the KMZ file
def add_timestamps_to_kmz(input_kmz_path, output_kmz_path):
    temp_dir = "temp_kmz_work"  # Temporary folder to extract KMZ contents
    os.makedirs(temp_dir, exist_ok=True)

    # Step 1: Extract the contents of the KMZ (ZIP) file
    with zipfile.ZipFile(input_kmz_path, 'r') as zip_ref:
        zip_ref.extractall(temp_dir)

    # Step 2: Find the KML file inside the extracted folder
    kml_file = None
    for file in os.listdir(temp_dir):
        if file.endswith(".kml"):
            kml_file = os.path.join(temp_dir, file)
            break
    if not kml_file:
        raise FileNotFoundError("No .kml file found inside the KMZ.")

    # Step 3: Parse the KML XML structure
    tree = ET.parse(kml_file)
    root = tree.getroot()
    ns = {
        'kml': 'http://www.opengis.net/kml/2.2'  # Define namespace for KML
    }

    placemark_count = 0  # Counter for added TimeStamp elements

    # Step 4: Iterate through each Folder node in the KML
    for folder in root.findall(".//kml:Folder", ns):
        folder_id = folder.attrib.get("id")  # Get the folder's ID
        if not folder_id:
            continue

        # Extract ISO timestamp from folder ID
        iso_dt = extract_iso_datetime(folder_id)
        if not iso_dt:
            continue

        # Step 5: Find all Placemarks inside this folder and add TimeStamp if missing
        for pm in folder.findall("kml:Placemark", ns):
            if pm.find("kml:TimeStamp", ns) is None:
                # Build and insert a TimeStamp XML element
                ts = ET.Element("TimeStamp")
                when = ET.SubElement(ts, "when")
                when.text = iso_dt
                pm.insert(0, ts)
                placemark_count += 1

    # Step 6: Save the modified KML back to disk
    tree.write(kml_file, encoding="utf-8", xml_declaration=True)

    # Step 7: Re-zip the contents into a new KMZ file
    with zipfile.ZipFile(output_kmz_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root_dir, _, files in os.walk(temp_dir):
            for file in files:
                file_path = os.path.join(root_dir, file)
                arcname = os.path.relpath(file_path, temp_dir)
                zipf.write(file_path, arcname)

    # Step 8: Clean up the temporary directory
    shutil.rmtree(temp_dir)

    # Final output
    print(f"Modified {placemark_count} Placemarks with timestamps.")
    print(f"Saved to: {output_kmz_path}")

# Entry point for command-line use
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Add TimeStamp to KMZ based on Folder IDs")
    parser.add_argument("input_kmz", help="Path to input KMZ file")
    parser.add_argument("output_kmz", help="Path to output KMZ file")
    args = parser.parse_args()
    add_timestamps_to_kmz(args.input_kmz, args.output_kmz)

