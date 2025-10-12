import pandas as pd
import re
import os
from typing import Tuple
import shutil  # <--- ADD THIS LINE


def clean_sku(sku):
    """Clean SKU according to the business rules"""
    if isinstance(sku, str):
        # Remove '- one digit' (e.g., 'GFSR001-1' to 'GFSR001')
        sku = re.sub(r'-\d$', '', sku)
        # Remove 'D' from the end of '17169958018552208D'
        if sku.endswith('D') and sku[:-1].isdigit():
            sku = sku[:-1]
        # Remove 'v2' at the end (case-insensitive, with optional space)
        sku = re.sub(r'\s*v2$', '', sku, flags=re.IGNORECASE)
        # Remove trailing spaces
        sku = sku.strip()
    return sku


def process_excel_report(file_path: str, output_dir: str) -> Tuple[str, str]:
    """
    Process the stock report Excel file and generate cleaned output

    Args:
        file_path: Path to the input Stock Report.xlsx file
        output_dir: Directory to save output files

    Returns:
        Tuple of (cleaned_stock_path, updated_zid_path)
    """

    # <--- ADD THE FOLLOWING BLOCK OF CODE HERE
    # Define the path to your template Zid-Products-update.xlsx
    template_zid_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates',
                                     'Zid-Products-update.xlsx')
    zid_output_path = os.path.join(output_dir, 'Zid-Products-update.xlsx')

    # Copy the template Zid-Products-update.xlsx to the session directory
    if os.path.exists(template_zid_path):
        shutil.copy(template_zid_path, zid_output_path)
    else:
        print(
            f"Warning: Template Zid-Products-update.xlsx not found at {template_zid_path}. A new Zid-Products-update.xlsx will be created if it doesn't exist.")
    # <--- END OF ADDED BLOCK

    xls = pd.ExcelFile(file_path)

    # Load sheets
    df_stock = xls.parse('Stock Report')
    df_problems = xls.parse('منتجات بها مشاكل ')
    df_no_update = xls.parse('منتجات لا يجب تحديثها ')

    # Rename columns for consistency
    df_no_update.rename(columns={'WH SKU#': 'ClientSkuID'}, inplace=True)

    # Step 1: Clean ClientSkuID column
    df_stock['ClientSkuID'] = df_stock['ClientSkuID'].astype(str).apply(clean_sku)
    df_problems['ClientSkuID'] = df_problems['ClientSkuID'].astype(str).apply(clean_sku)
    df_no_update['ClientSkuID'] = df_no_update['ClientSkuID'].astype(str).apply(clean_sku)

    # Step 2: Delete SKUs based on prefixes (case-insensitive)
    skus_to_delete_prefixes = [
        'Both-Jed', 'TRX-HG', 'loca', 'Advertising boxes', 'flanges', 'Wallbolt',
        'wallanchor', 'Rackbolt', 'G-MMA', 'PR', 'wallanchor' ,'flangebolt18x100'
    ]

    # Create a regex pattern for all prefixes
    pattern = '^(?:' + '|'.join(re.escape(p) for p in skus_to_delete_prefixes) + ').*'
    df_stock = df_stock[~df_stock['ClientSkuID'].str.contains(pattern, case=False, na=False)]

    # Step 3: Delete SKUs from problem and no-update lists
    skus_to_remove = pd.concat([
        df_problems['ClientSkuID'],
        df_no_update['ClientSkuID']
    ]).unique()

    df_stock = df_stock[~df_stock['ClientSkuID'].isin(skus_to_remove)]

    # Step 4: Handle duplicated SKUs (keep higher quantity)
    df_stock['Avail Qty'] = pd.to_numeric(df_stock['Avail Qty'], errors='coerce')
    df_stock.dropna(subset=['Avail Qty'], inplace=True)
    df_stock = df_stock.sort_values(by='Avail Qty', ascending=False).drop_duplicates(
        subset=['ClientSkuID'], keep='first'
    )

    # Step 5: Adjust 'Avail Qty' for 'Dumbbell' or 'Rubber Plates'
    df_stock['Description'] = df_stock['Description'].astype(str)
    mask = df_stock['Description'].str.contains('Dumbbell|Rubber Plates', case=False, na=False)
    df_stock.loc[mask, 'Avail Qty'] = (df_stock.loc[mask, 'Avail Qty'] // 2).astype(int)

    # Step 6: Create 'updated' sheet with required columns
    df_updated = df_stock[['ClientSkuID', 'Avail Qty']].copy()

    def generate_zidsku(sku):
        if isinstance(sku, str):
            if sku.isdigit():
                return 'Z.78351.' + sku
            else:
                return sku
        return sku

    df_updated['ZIDSKU'] = df_updated['ClientSkuID'].apply(generate_zidsku)
    df_updated = df_updated[['ClientSkuID', 'ZIDSKU', 'Avail Qty']]

    # Save the cleaned data
    cleaned_output_path = os.path.join(output_dir, 'cleaned_stock_report.xlsx')
    with pd.ExcelWriter(cleaned_output_path, engine='openpyxl') as writer:
        df_updated.to_excel(writer, sheet_name='updated', index=False)

    # Update Zid-Products-update.xlsx
    # The zid_output_path is now defined at the beginning of the function
    update_zid_products_excel(cleaned_output_path, zid_output_path, df_updated)

    return cleaned_output_path, zid_output_path


def update_zid_products_excel(cleaned_stock_path: str, zid_products_path: str, df_cleaned: pd.DataFrame):
    """
    Update the Zid-Products-update.xlsx file with new SKU and quantity data.

    Args:
        cleaned_stock_path: Path to cleaned stock report (not directly used, but kept for signature consistency)
        zid_products_path: Path to the existing Zid-Products-update.xlsx file
        df_cleaned: Cleaned DataFrame with stock data
    """
    try:
        # Load the existing Zid-Products-update.xlsx file
        df_zid = pd.read_excel(zid_products_path, sheet_name='Sheet1', header=0)
    except FileNotFoundError:
        # If the file doesn't exist, create a new DataFrame with the expected columns
        # This assumes a standard set of columns for Zid-Products-update.xlsx
        # If the user provides a template, it would be better to load that.
        print(f"Warning: {zid_products_path} not found. Creating a new file with default columns.")
        df_zid = pd.DataFrame(columns=[
            'sku', 'quantity', 'product_id', 'name', 'description', 'price',
            'category', 'brand', 'image_url', 'status'
        ])

    # Load the cleaned stock report
    df_cleaned = pd.read_excel(cleaned_stock_path, sheet_name='updated')

    # If the DataFrame is empty, create rows to match the cleaned data
    if len(df_zid) == 0:
        # Create empty rows to match the number of cleaned data rows
        df_zid = pd.DataFrame(index=range(len(df_cleaned)), columns=df_zid.columns)

    # Clear existing data in 'sku' and 'quantity' columns
    if 'sku' in df_zid.columns:
        df_zid['sku'] = None
    if 'quantity' in df_zid.columns:
        df_zid['quantity'] = None

    # Determine the number of rows to update
    num_rows_to_update = min(len(df_cleaned), len(df_zid))

    # Copy ZIDSKU to 'sku' and Avail Qty to 'quantity'
    if 'sku' in df_zid.columns:
        df_zid.loc[:num_rows_to_update - 1, 'sku'] = df_cleaned['ZIDSKU'].iloc[:num_rows_to_update].values
    if 'quantity' in df_zid.columns:
        df_zid.loc[:num_rows_to_update - 1, 'quantity'] = df_cleaned['Avail Qty'].iloc[:num_rows_to_update].values

    # Save the updated Zid-Products-update.xlsx
    # Overwrite the entire sheet with the modified DataFrame, including the header
    with pd.ExcelWriter(zid_products_path, engine='openpyxl', mode='w') as writer:
        df_zid.to_excel(writer, sheet_name='Sheet1', index=False, header=True)
