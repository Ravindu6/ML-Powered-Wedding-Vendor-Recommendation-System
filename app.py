from flask import Flask, jsonify, request
from flask_cors import CORS  # type: ignore
import pandas as pd
import numpy as np
import json

app = Flask(__name__)
CORS(app)

# Define the mapping of vendor types to search strings
vendorTypeMapping = {
    "Photography and Videography": "Photographers,Videographers",
    "Hotels": "Wedding Hotels",
    "Bridal Salon": "Bridal Salons",
    "DJ": "DJ",
    "Wedding Planner": "Wedding Event Planners",
}

# Load data
@app.route('/recommend', methods=['GET'])
def get_vendors():
    # Load and clean data
    sort_data = pd.read_csv('sorted_vendors_with_final_score_new')
    sort_data = sort_data.replace({np.nan: None})  # Convert NaN to None (valid JSON)

    # Convert float 0.0 to int 0 in the response
    def convert_floats(obj):
        if isinstance(obj, float) and obj.is_integer():
            return int(obj)  # Convert to int if it's a whole number
        return obj

    # Convert DataFrame to JSON
    json_data = json.loads(sort_data.to_json(orient="records"))
    json_data = [{k: convert_floats(v) for k, v in item.items()} for item in json_data]

    # Get query parameters
    search_query = request.args.get('searchQuery', '').lower()  # Default to empty string if not provided
    location = request.args.get('location', '').lower()
    vendor_types = request.args.get('category', '').split(',')  # Extract selected vendor types

    # Apply search query filter across all fields
    filtered_data = json_data
    if search_query:
        filtered_data = [
            vendor for vendor in filtered_data
            if any(search_query in str(vendor.get(field, '')).lower() for field in vendor)
        ]

    # Apply vendor type filter based on the searchString
    if vendor_types:
        filtered_data = [
            vendor for vendor in filtered_data
            if any(vendorTypeMapping.get(vendor_type, '') in (vendor.get('searchString') or '') for vendor_type in vendor_types)
        ]

    # Apply location filter using the 'original_city' column
    if location:
        filtered_data = [
            vendor for vendor in filtered_data
            if location in (vendor.get('original_city', '').lower() or vendor.get('nearby', '').lower())
        ]

    # If no vendors found, return a message
    if not filtered_data:
        return jsonify({"message": "No vendors found"})

    # Create a dictionary to store vendors by category
    vendors_by_category = {
        "Hotels": [],
        "Bridal Salon": [],
        "DJ": [],
        "Wedding Planner": [],
        "Photography and Videography": []
    }

    # Group vendors by category
    for vendor in filtered_data:
        for vendor_type, search_string in vendorTypeMapping.items():
            if search_string in vendor.get('searchString', ''):
                vendors_by_category[vendor_type].append(vendor)

    # Fetch the top 5 vendors from each category
    top_vendors = []

    # Fetch the top 5 vendors from each category, keeping them in the specified order
    for category in ["Hotels", "Bridal Salon", "DJ", "Wedding Planner", "Photography and Videography"]:
        # Sort each category's vendors by final_score in descending order
        sorted_vendors = sorted(vendors_by_category[category], key=lambda x: x.get('final_score', 0), reverse=True)
        top_vendors.extend(sorted_vendors[:5])  # Append the top 5 from this category

    # Return the final sorted vendors in the desired order
    return jsonify(top_vendors)

if __name__ == '__main__':
    app.run(debug=True, port=5000, host='192.168.1.135')
