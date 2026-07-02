#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import sys
import csv
import argparse
from datetime import datetime, date
from dotenv import load_dotenv
import mysql.connector

# Load environment variables
DEFAULT_ENV_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '.env'))

def get_db_connection(env_path=None):
    if env_path and os.path.exists(env_path):
        load_dotenv(env_path)
    elif os.path.exists(DEFAULT_ENV_PATH):
        load_dotenv(DEFAULT_ENV_PATH)
    else:
        load_dotenv() # Try default .env loading

    db_config = {
        'host': os.getenv('DB_HOST'),
        'user': os.getenv('DB_USER'),
        'password': os.getenv('DB_PASS'),
        'database': os.getenv('DB_NAME'),
        'port': int(os.getenv('DB_PORT', 3306))
    }
    
    if not all([db_config['host'], db_config['user'], db_config['password'], db_config['database']]):
        raise ValueError("Missing database credentials in environment configuration.")
        
    return mysql.connector.connect(**db_config)

def log_job_message(log_conn, message, process="Import Sales"):
    """
    Inserts a log message into the Job_Logs table using a DEDICATED connection
    that is separate from the main transaction connection. This ensures that
    log commits never accidentally commit or interfere with the main transaction.
    """
    cursor = log_conn.cursor()
    try:
        cursor.execute("SELECT MAX(ID_Process) FROM Job_Logs")
        max_id = cursor.fetchone()[0]
        new_id = (max_id or 0) + 1
        
        cursor.execute(
            "INSERT INTO Job_Logs (ID_Process, Process, Message, Date_Log) VALUES (%s, %s, %s, %s)",
            (new_id, process, message, datetime.now())
        )
        log_conn.commit()
        print(f"[{process}] {message}")
    except Exception as e:
        log_conn.rollback()
        print(f"Failed to write log to DB: {e}. Message was: {message}", file=sys.stderr)
    finally:
        cursor.close()

def normalize_header(h):
    # Remove accent marks and special characters
    replacements = {
        'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u',
        'Á': 'A', 'É': 'E', 'Í': 'I', 'Ó': 'O', 'Ú': 'U',
        'ñ': 'n', 'Ñ': 'N', 'ü': 'u', 'Ü': 'U'
    }
    normalized = "".join(replacements.get(c, c) for c in h)
    normalized = normalized.lower().strip()
    normalized = normalized.replace(' ', '_').replace('.', '').replace('-', '_').replace('(', '').replace(')', '')
    return normalized

def safe_int(val, default=0):
    if not val:
        return default
    val = val.strip()
    if not val or val == '#':
        return default
    try:
        return int(float(val))
    except ValueError:
        return default

def calculate_last_3_months_range(year, month):
    # PB Logic:
    # v_month_ant = v_month_act - 1 (with year rollover)
    # v_month_3mago = v_month_ant - 3 (with year rollover)
    # Start: v_year_3mago-v_month_3mago-01
    # End: last day of v_month_ant
    v_month_act = month
    v_year_act = year
    
    v_month_ant = v_month_act - 1
    if v_month_ant == 0:
        v_month_ant = 12
        v_year_ant = v_year_act - 1
    else:
        v_year_ant = v_year_act
        
    v_month_3mago = v_month_ant
    v_year_3mago = v_year_ant
    for _ in range(3):
        v_month_3mago -= 1
        if v_month_3mago == 0:
            v_month_3mago = 12
            v_year_3mago -= 1
            
    f1 = date(v_year_3mago, v_month_3mago, 1)
    
    # Calculate last day of v_month_ant
    if v_month_ant == 12:
        f2 = date(v_year_ant, 12, 31)
    else:
        # First day of next month minus one day
        next_month = v_month_ant + 1
        next_year = v_year_ant
        if next_month == 13:
            next_month = 1
            next_year += 1
        f2 = date(next_year, next_month, 1) - mysql.connector.conversion.datetime.timedelta(days=1)
        
    return f1, f2

def sync_sales_process(mode, file_path=None, env_path=None, target_year=None, target_month=None, dry_run=False):
    # Establish connection
    try:
        conn = get_db_connection(env_path)
        # Dedicated second connection ONLY for logging — completely isolated from
        # the main transaction so log commits never commit main transaction data.
        log_conn = get_db_connection(env_path)
    except Exception as e:
        print(f"Error connecting to database: {e}", file=sys.stderr)
        sys.exit(1)
        
    # Set default dates if not provided
    if target_year is None or target_month is None:
        today = datetime.today()
        if mode == 'current_month':
            target_year = today.year
            target_month = today.month
        elif mode == 'last_month':
            target_month = today.month - 1
            if target_month == 0:
                target_month = 12
                target_year = today.year - 1
            else:
                target_year = today.year
                
    # Set default file path if not provided
    if file_path is None:
        if mode == 'current_month':
            file_path = os.getenv('SALES_DAILY_PATH', r"C:\sftp\Sales_Database_Fixed.csv")
        else:
            file_path = os.getenv('SALES_MONTHLY_PATH', r"C:\sftp\Sales_Database_Last_Month_Fixed.csv")
            
    # Fallback to local workspace if file doesn't exist in sftp
    if not os.path.exists(file_path):
        local_name = os.path.basename(file_path)
        if os.path.exists(local_name):
            print(f"File not found at {file_path}, falling back to local file {local_name}")
            file_path = local_name
        else:
            log_job_message(log_conn, f"Error: CSV file not found at {file_path} or current directory.")
            conn.close()
            sys.exit(1)
            
    log_job_message(log_conn, f"Starting Sync Sales for period {target_year}-{target_month:02d} using file {file_path}")
    
    # Load entire data into memory for validation
    csv_rows = []
    try:
        with open(file_path, mode='r', encoding='latin1') as f:
            reader = csv.reader(f)
            header = next(reader)
            normalized_header = [normalize_header(h) for h in header]
            
            # Map column names to indexes
            col_map = {name: idx for idx, name in enumerate(normalized_header)}
            
            # Ensure required header fields are present
            required_fields = ['year', 'month_alone', 'day', 'sales_rep_code', 'customer_code', 'item_code']
            for field in required_fields:
                if field not in col_map:
                    raise KeyError(f"Required column '{field}' not found in CSV header.")
            
            for row in reader:
                if not row or not any(row):
                    continue
                csv_rows.append(row)
    except Exception as e:
        log_job_message(log_conn, f"Error reading CSV file: {e}")
        conn.close()
        sys.exit(1)
        
    if not csv_rows:
        log_job_message(log_conn, "Error: No data to Sync.")
        conn.close()
        sys.exit(1)
        
    # Validate the first row period matches target period
    try:
        first_row = csv_rows[0]
        first_year_str = first_row[col_map['year']].strip()
        first_month_str = first_row[col_map['month_alone']].strip()
        
        # Convert to int
        first_year = safe_int(first_year_str)
        first_month = safe_int(first_month_str)
        
        if first_year != target_year or first_month != target_month:
            log_job_message(log_conn, f"Error: The period that you are trying to Sync ({target_year}-{target_month:02d}) doesn't match with the data's period ({first_year}-{first_month:02d})")
            conn.close()
            sys.exit(1)
    except Exception as e:
        log_job_message(log_conn, f"Error validating period of first row: {e}")
        conn.close()
        sys.exit(1)
        
    # Load database cache for validation
    print("Retrieving Master Data Cache...")
    cursor = conn.cursor()
    
    cursor.execute("SELECT SalesRep_Code FROM SalesReps")
    salesreps_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT DC_Code FROM DistCenters")
    distcenters_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT Territory_ID FROM Territories")
    territories_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT Zone_Code FROM Zones")
    zones_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT DistCh_Code FROM DistChannels")
    distchannels_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT Company_ID FROM Companies")
    companies_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT sector_code FROM Sectors")
    sectors_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT category_code FROM Categories")
    categories_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT subcategory_code FROM SubCategories")
    subcategories_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT line_code FROM Material_Lines")
    lines_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT subline_code FROM Sublines")
    sublines_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT brand_code FROM Brands")
    brands_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT subbrand_code FROM Subbrands")
    subbrands_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT material_code FROM Materials")
    materials_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT cust_id FROM Customers")
    customers_cache = set(row[0] for row in cursor.fetchall())
    
    cursor.execute("SELECT MAX(ID) FROM Sales")
    max_sales_id = cursor.fetchone()[0] or 0
    
    cursor.close()
    
    # Dictionaries to hold new records to insert
    new_salesreps = {}
    new_distcenters = {}
    new_territories = {}
    new_zones = {}
    new_distchannels = {}
    new_companies = {}
    new_sectors = {}
    new_categories = {}
    new_subcategories = {}
    new_lines = {}
    new_sublines = {}
    new_brands = {}
    new_subbrands = {}
    
    new_materials = {}
    new_customers = {}
    
    sales_records = []
    
    print("Processing CSV rows in memory...")
    for idx, row in enumerate(csv_rows):
        # Row period validation
        try:
            r_year = safe_int(row[col_map['year']])
            r_month = safe_int(row[col_map['month_alone']])
        except Exception:
            # Skip rows that cannot parse year/month (e.g. empty rows or footer)
            continue
            
        if r_year != target_year or r_month != target_month:
            log_job_message(log_conn, f"Error: The period that you are trying to Sync doesn't match with the data's period, row number: {idx + 2}")
            conn.close()
            sys.exit(1)
            
        # Parse Date
        day_str = row[col_map['day']].strip()
        # PB right(day_str, 2)
        if len(day_str) >= 2 and day_str[-2:].isdigit():
            day_val = int(day_str[-2:])
        else:
            day_val = 0
            
        if 1 <= day_val <= 31:
            row_date = datetime(target_year, target_month, day_val, 0, 0, 0)
        else:
            row_date = datetime(1900, 1, 1, 0, 0, 0)
            
        # Extract fields
        salesrep_code = safe_int(row[col_map['sales_rep_code']])
        salesrep_name = row[col_map['sales_rep_name']].strip()
        shipping_point = row[col_map['shipping_point']].strip()
        dc_code = row[col_map['distribution_center_code']].strip()
        dc_name = row[col_map['distribution_center']].strip()
        territory_code = row[col_map['territory_code']].strip()
        territory_name = row[col_map['territory']].strip()
        zone_code = row[col_map['zone_code']].strip()
        zone_name = row[col_map['zone']].strip()
        distch_code = row[col_map['distribution_channel_code']].strip()
        distch_name = row[col_map['distribution_channel']].strip()
        payer_code = row[col_map['payer_code']].strip()
        hierarchy_cust = row[col_map['jerarquia_clientes']].strip()
        format_level_i = row[col_map['format_level_i']].strip()
        format_level_ii = row[col_map['format_level_ii']].strip()
        customer_code = row[col_map['customer_code']].strip()
        customer_name = row[col_map['customer_name']].strip()
        customer_address = row[col_map['customer_address']].strip()
        city = row[col_map['city']].strip()
        state = row[col_map['state']].strip()
        sales_office_code = row[col_map['sales_office_code']].strip()
        company_id = row[col_map['manufacturing_company_code']].strip()
        manufacturing_company = row[col_map['manufacturing_company']].strip()
        sector_code = row[col_map['division_code']].strip()
        sector_name = row[col_map['division']].strip()
        material_code = row[col_map['item_code']].strip()
        material_name = row[col_map['item_name']].strip()
        category_code = row[col_map['category_code']].strip()
        category_name = row[col_map['category']].strip()
        subcategory_code = row[col_map['subcategory_code']].strip()
        subcategory_name = row[col_map['subcategory']].strip()
        line_code = row[col_map['line_code']].strip()
        line_name = row[col_map['product_line']].strip()
        subline_code = row[col_map['subline_code']].strip()
        subline_name = row[col_map['product_subline']].strip()
        brand_code = row[col_map['brand_code']].strip()
        brand_name = row[col_map['brand']].strip()
        subbrand_code = row[col_map['sub_brand_code']].strip()
        subbrand_name = row[col_map['sub_brand']].strip()
        
        invoice_type = row[col_map['invoice_type']].strip()
        bill_type = row[col_map['bill_type']].strip()
        invoice = row[col_map['invoice']].strip()
        po_number = row[col_map['po_number']].strip()
        
        # Decimal values
        def get_decimal(col_name):
            if col_name not in col_map:
                return 0.0
            val = row[col_map[col_name]].strip()
            if not val or val == '#':
                return 0.0
            # Remove thousands separator comma (e.g. "1,438.00" -> "1438.00")
            val = val.replace(',', '')
            try:
                return float(val)
            except ValueError:
                return 0.0
                
        gross_sales = get_decimal('gross_sales_usd')
        discounts = get_decimal('discounts_usd')
        returns = get_decimal('returns_usd')
        net_sales = get_decimal('net_sales_usd')
        sales_units = get_decimal('sales_units_un')
        sales_kgs = get_decimal('sales_kilos_kg')
        sales_cases = get_decimal('sales_cases')
        sales_eq_cases = get_decimal('sales_eq_cases')
        budget_net = get_decimal('ppto_neto_usd')
        budget_kgs = get_decimal('ppto_neto_kilos')
        budget_cases = get_decimal('ppto_neto_unidades')
        
        standard_designation = row[col_map['standard_designation']].strip()
        linebrand = row[col_map['linea_marca']].strip()
        type_position = row[col_map['codigo_tipo_de_posicion']].strip()
        
        quota_net_usd = get_decimal('quota_neto_usd')
        quota_net_units = get_decimal('quota_neto_unidades')
        
        cust_group2_code = row[col_map['customer_group_2_code']].strip()
        cust_group2 = row[col_map['customer_group_2']].strip()
        cust_group3_code = row[col_map['customer_group_3_code']].strip()
        cust_group3 = row[col_map['customer_group_3']].strip()
        cust_group4_code = row[col_map['customer_group_4_code']].strip()
        cust_group4 = row[col_map['customer_group_4']].strip()
        
        business = row[col_map['business']].strip()
        kind_of_sales = row[col_map['kind_of_sale']].strip()
        territory_group = row[col_map['territory_group']].strip()
        division_cusa = row[col_map['division_cusa']].strip()
        cost_usd = get_decimal('cost_usd')
        
        # Check and collect missing entities
        if salesrep_code not in salesreps_cache:
            new_salesreps[salesrep_code] = salesrep_name
            salesreps_cache.add(salesrep_code)
            
        if dc_code not in distcenters_cache:
            new_distcenters[dc_code] = dc_name
            distcenters_cache.add(dc_code)
            
        if territory_code not in territories_cache:
            new_territories[territory_code] = territory_name
            territories_cache.add(territory_code)
            
        if zone_code not in zones_cache:
            new_zones[zone_code] = zone_name
            zones_cache.add(zone_code)
            
        if distch_code not in distchannels_cache:
            new_distchannels[distch_code] = distch_name
            distchannels_cache.add(distch_code)
            
        if company_id not in companies_cache:
            new_companies[company_id] = manufacturing_company
            companies_cache.add(company_id)
            
        if sector_code not in sectors_cache:
            new_sectors[sector_code] = sector_name
            sectors_cache.add(sector_code)
            
        if category_code not in categories_cache:
            new_categories[category_code] = category_name
            categories_cache.add(category_code)
            
        if subcategory_code not in subcategories_cache:
            new_subcategories[subcategory_code] = subcategory_name
            subcategories_cache.add(subcategory_code)
            
        if line_code not in lines_cache:
            new_lines[line_code] = line_name
            lines_cache.add(line_code)
            
        if subline_code not in sublines_cache:
            new_sublines[subline_code] = subline_name
            sublines_cache.add(subline_code)
            
        if brand_code not in brands_cache:
            new_brands[brand_code] = brand_name
            brands_cache.add(brand_code)
            
        if subbrand_code not in subbrands_cache:
            new_subbrands[subbrand_code] = subbrand_name
            subbrands_cache.add(subbrand_code)
            
        # Layer 2 entities
        if material_code not in materials_cache:
            new_materials[material_code] = {
                'material_name': material_name,
                'category_code': category_code,
                'subcategory_code': subcategory_code,
                'line_code': line_code,
                'subline_code': subline_code,
                'brand_code': brand_code,
                'subbrand_code': subbrand_code,
                'sector_code': sector_code,
                'company_id': company_id
            }
            materials_cache.add(material_code)
            
        if customer_code not in customers_cache:
            new_customers[customer_code] = {
                'cust_name': customer_name,
                'cust_street': customer_address,
                'cust_city': city,
                'cust_state': state.strip()[:2].upper(),
                'cust_salesof': sales_office_code,
                'cust_channel': distch_code,
                'cust_salesdistr': zone_code,
                'cust_Territory_ID': territory_code,
                'cust_salesrep_code': salesrep_code
            }
            customers_cache.add(customer_code)
            
        # Sales record
        max_sales_id += 1
        sales_records.append((
            max_sales_id, target_year, target_month, row_date, salesrep_code, shipping_point, dc_code,
            payer_code, hierarchy_cust, format_level_i, format_level_ii, customer_code, territory_code,
            zone_code, distch_code, company_id, manufacturing_company, sector_code, material_code,
            invoice_type, bill_type, invoice, po_number, gross_sales, discounts, returns, net_sales,
            sales_units, sales_kgs, sales_cases, sales_eq_cases, budget_net, budget_kgs, budget_cases,
            standard_designation, linebrand, type_position, quota_net_usd, quota_net_units,
            cust_group2_code, cust_group2, cust_group3_code, cust_group3, cust_group4_code, cust_group4,
            business, kind_of_sales, territory_group, division_cusa, cost_usd
        ))
        
    print(f"Collected new entities to insert:")
    print(f"  SalesReps: {len(new_salesreps)}")
    print(f"  DistCenters: {len(new_distcenters)}")
    print(f"  Territories: {len(new_territories)}")
    print(f"  Zones: {len(new_zones)}")
    print(f"  DistChannels: {len(new_distchannels)}")
    print(f"  Companies: {len(new_companies)}")
    print(f"  Sectors: {len(new_sectors)}")
    print(f"  Categories: {len(new_categories)}")
    print(f"  SubCategories: {len(new_subcategories)}")
    print(f"  Material_Lines: {len(new_lines)}")
    print(f"  Sublines: {len(new_sublines)}")
    print(f"  Brands: {len(new_brands)}")
    print(f"  Subbrands: {len(new_subbrands)}")
    print(f"  Materials: {len(new_materials)}")
    print(f"  Customers: {len(new_customers)}")
    print(f"  Sales Rows: {len(sales_records)}")

    # Start database transaction
    cursor = conn.cursor()
    try:
        # Disable autocommit to ensure atomic transaction
        conn.autocommit = False
        
        # 1. Delete existing sales for period
        log_job_message(log_conn, "Deleting Sales to Replace........")
        cursor.execute("DELETE FROM Sales WHERE Year_ = %s AND Month_ = %s", (target_year, target_month))
        print(f"Deleted {cursor.rowcount} existing rows from Sales.")
        
        # 2. Bulk insert Layer 1 new master records
        if new_salesreps:
            cursor.executemany("INSERT INTO SalesReps (SalesRep_Code, SalesRep_Name) VALUES (%s, %s)", list(new_salesreps.items()))
        if new_distcenters:
            cursor.executemany("INSERT INTO DistCenters (DC_Code, DC_Name) VALUES (%s, %s)", list(new_distcenters.items()))
        if new_territories:
            cursor.executemany("INSERT INTO Territories (Territory_ID, Territory_Name) VALUES (%s, %s)", list(new_territories.items()))
        if new_zones:
            cursor.executemany("INSERT INTO Zones (Zone_Code, Zone_Name) VALUES (%s, %s)", list(new_zones.items()))
        if new_distchannels:
            cursor.executemany("INSERT INTO DistChannels (DistCh_Code, DistCh_Name) VALUES (%s, %s)", list(new_distchannels.items()))
        if new_companies:
            cursor.executemany("INSERT INTO Companies (Company_ID, Company_Name) VALUES (%s, %s)", list(new_companies.items()))
        if new_sectors:
            cursor.executemany("INSERT INTO Sectors (sector_code, sector_name) VALUES (%s, %s)", list(new_sectors.items()))
        if new_categories:
            cursor.executemany("INSERT INTO Categories (category_code, category_name) VALUES (%s, %s)", list(new_categories.items()))
        if new_subcategories:
            cursor.executemany("INSERT INTO SubCategories (subcategory_code, subcategory_name) VALUES (%s, %s)", list(new_subcategories.items()))
        if new_lines:
            cursor.executemany("INSERT INTO Material_Lines (line_code, line_name) VALUES (%s, %s)", list(new_lines.items()))
        if new_sublines:
            cursor.executemany("INSERT INTO Sublines (subline_code, subline_name) VALUES (%s, %s)", list(new_sublines.items()))
        if new_brands:
            cursor.executemany("INSERT INTO Brands (brand_code, brand_name) VALUES (%s, %s)", list(new_brands.items()))
        if new_subbrands:
            cursor.executemany("INSERT INTO Subbrands (subbrand_code, subbrand_name) VALUES (%s, %s)", list(new_subbrands.items()))
            
        # 3. Bulk insert Layer 2 new master records
        if new_materials:
            materials_data = [
                (code, val['material_name'], val['category_code'], val['subcategory_code'], val['line_code'],
                 val['subline_code'], val['brand_code'], val['subbrand_code'], val['sector_code'], val['company_id'])
                for code, val in new_materials.items()
            ]
            cursor.executemany(
                "INSERT INTO Materials (material_code, material_name, category_code, subcategory_code, line_code, subline_code, brand_code, subbrand_code, sector_code, Company_ID) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                materials_data
            )
            
        if new_customers:
            customers_data = [
                (code, val['cust_name'], val['cust_street'], val['cust_city'], val['cust_state'],
                 val['cust_salesof'], val['cust_channel'], val['cust_salesdistr'], val['cust_Territory_ID'], val['cust_salesrep_code'])
                for code, val in new_customers.items()
            ]
            cursor.executemany(
                "INSERT INTO Customers (cust_id, cust_name, cust_street, cust_city, cust_state, cust_salesof, cust_channel, cust_salesdistr, cust_Territory_ID, cust_salesrep_code) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                customers_data
            )
            
        # 4. Bulk insert Sales records
        log_job_message(log_conn, "Copying Sales..........")
        sales_insert_sql = """
            INSERT INTO Sales (
                ID, Year_, Month_, Date_, SalesRep_Code, Shipping_Point, DC_Code, Payer_Code, Hierarchy_Cust,
                Format_Level_I, Format_Level_II, Customer_Code, Territory_Code, Zone_Code, DistCh_Code,
                Company_ID, Manufacturing_Company, Sector_Code, material_code, Invoice_Type, Bill_Type,
                Invoice, PO_Number, Gross_Sales, Discounts, Returns, Net_Sales, Sales_Units, Sales_Kgs,
                Sales_Cases, Sales_Eq_Cases, Budget_Net, Budget_kgs, Budget_Cases, Standard_Designation,
                LineBrand, Type_Position, Quota_Net_USD, Quota_Net_Units, Cust_Group2_Code, Cust_Group2,
                Cust_Group3_Code, Cust_Group3, Cust_Group4_Code, Cust_Group4, Business, Kind_of_Sales,
                Territory_Group, Division_CUSA, Cost_usd
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s
            )
        """
        
        # Batch insert
        batch_size = 5000
        for i in range(0, len(sales_records), batch_size):
            batch = sales_records[i:i+batch_size]
            cursor.executemany(sales_insert_sql, batch)
            
        print(f"Successfully inserted {len(sales_records)} rows into Sales.")
        
        if dry_run:
            print("DRY RUN: Rolling back sales sync transactions.")
            conn.rollback()
        else:
            conn.commit()
            log_job_message(log_conn, "Message: Sync Completed!")
            
        # 5. Customer last 3 months sales refresh
        f1, f2 = calculate_last_3_months_range(target_year, target_month)
        print(f"Recalculating Customers' sales for 3-month range: {f1} to {f2}")
        
        # We update sales_last_3months for ALL customers:
        # - Customers WITH sales in the period → set to the actual sum
        # - Customers WITHOUT sales in the period → reset to 0 (fix vs old PowerBuilder bug)
        update_cust_sql = """
            UPDATE Customers c
            LEFT JOIN (
                SELECT Customer_Code, SUM(Net_Sales) AS total_sales
                FROM Sales
                WHERE Date_ >= %s AND Date_ <= %s
                GROUP BY Customer_Code
            ) s ON c.cust_id = s.Customer_Code
            SET c.sales_last_3months = COALESCE(s.total_sales, 0)
        """
        if dry_run:
            print("DRY RUN: Skipping Customer sales recalculation DB update.")
        else:
            cursor.execute(update_cust_sql, (f1, f2))
            conn.commit()
            print(f"Updated {cursor.rowcount} Customers with last 3 months sales.")
            
    except Exception as e:
        conn.rollback()
        log_job_message(log_conn, f"Error during sales sync transaction: {e}")
        conn.close()
        sys.exit(1)
        
    cursor.close()
    conn.close()
    log_conn.close()
    print("Sync Sales Process finished successfully.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Synchronize CPower Sales CSV to MySQL Database.")
    parser.add_argument("mode", choices=["current_month", "last_month"], help="Run mode for current month or last month closure.")
    parser.add_argument("--file", help="Path to the Sales CSV file (optional override).")
    parser.add_argument("--env", help="Path to the .env file containing database credentials (optional).")
    parser.add_argument("--year", type=int, help="Manual override for Year (optional).")
    parser.add_argument("--month", type=int, help="Manual override for Month (optional).")
    parser.add_argument("--dry-run", action="store_true", help="Perform dry run without committing database changes.")
    
    args = parser.parse_args()
    
    sync_sales_process(
        mode=args.mode,
        file_path=args.file,
        env_path=args.env,
        target_year=args.year,
        target_month=args.month,
        dry_run=args.dry_run
    )
