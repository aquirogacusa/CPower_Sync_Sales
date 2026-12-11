#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# CPower Sync Sales - Synchronize CPower Sales to MySQL Database.
#
# Supported source formats:
#   1) Excel workbook (CPower_Sales_EndofMonth.xlsx) with two sheets:
#        - Sales_Database : sales detail (includes item_code)
#        - Budget_Database: budget detail WITHOUT item_code. The budget is
#          assigned to the "most representative item" of each line/brand
#          combination, so the mandatory item_code of the Sales table is
#          satisfied while keeping the budget detail by customer.
#   2) Legacy single-sheet CSV (same 86-column structure, budget rows with
#      item_code) kept for On-Demand re-processing of historical months.

import os
import sys
import csv
import argparse
from datetime import datetime, date, timedelta
from dotenv import load_dotenv
import mysql.connector
import openpyxl

# Load environment variables
DEFAULT_ENV_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '.env'))

# New multi-sheet Excel source (same production location as the legacy CSV)
DEFAULT_SALES_XLSX = r"C:\sftp\CPower_Sales_EndofMonth.xlsx"
SALES_SHEET_NAME = "Sales_Database"
BUDGET_SHEET_NAME = "Budget_Database"
EXCEL_EXTS = ('.xlsx', '.xlsm')

NO_DATE = datetime(1900, 1, 1)

REQUIRED_FIELDS_CSV = ['year', 'month_alone', 'day', 'sales_rep_code', 'customer_code', 'item_code']
REQUIRED_FIELDS_SALES_SHEET = REQUIRED_FIELDS_CSV + ['line_code', 'brand_code']
REQUIRED_FIELDS_BUDGET_SHEET = ['year', 'month_alone', 'sales_rep_code', 'customer_code', 'line_code', 'brand_code']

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
    that is separate from the main transaction. This ensures that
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

def sval(v):
    """Normalizes a raw cell value (CSV string or Excel object) to a stripped string."""
    if v is None:
        return ''
    if isinstance(v, str):
        s = v.strip()
    else:
        s = str(v).strip()
    # BW-style multivalue marker used by the budget sheet when a dimension spans
    # several values. Normalized to '#' ("Not assigned"), the placeholder already
    # present in every master table, so it fits all code column widths.
    if s == '#MULTIVALUE':
        return '#'
    return s

def safe_int(val, default=0):
    if val is None or isinstance(val, bool):
        return default
    if isinstance(val, int):
        return val
    if isinstance(val, float):
        return int(val)
    s = str(val).strip()
    if not s or s == '#':
        return default
    try:
        return int(float(s.replace(',', '')))
    except ValueError:
        return default

def safe_num(val, default=0.0):
    if val is None or isinstance(val, bool):
        return default
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    if not s or s == '#':
        return default
    try:
        return float(s.replace(',', ''))
    except ValueError:
        return default

def parse_row_day(raw_day):
    """
    Extracts the day of month from the Day column (e.g. '2026.11.02').
    Budget rows come with an empty Day (legacy CSV used '#'), which returns 0
    and produces the historical NO_DATE (1900-01-01).
    """
    if isinstance(raw_day, (datetime, date)):
        return raw_day.day
    day_str = sval(raw_day)
    if len(day_str) >= 2 and day_str[-2:].isdigit():
        return int(day_str[-2:])
    return 0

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
        f2 = date(next_year, next_month, 1) - timedelta(days=1)

    return f1, f2

def read_sheet_header(ws, sheet_label):
    """Reads and normalizes the header row of a worksheet. Returns the column map."""
    it = ws.iter_rows(min_row=1, max_row=1, values_only=True)
    header = next(it, None)
    if header is None:
        raise ValueError(f"Sheet '{sheet_label}' is empty (no header row found).")
    normalized_header = [normalize_header(sval(h)) for h in header]
    return {name: idx for idx, name in enumerate(normalized_header)}

def validate_required_columns(col_map, required_fields, sheet_label):
    for field in required_fields:
        if field not in col_map:
            raise KeyError(f"Required column '{field}' not found in '{sheet_label}' header.")

def pad_row(raw, width):
    """Pads a read-only worksheet row with None values up to the expected width."""
    if len(raw) < width:
        return raw + (None,) * (width - len(raw))
    return raw

def validate_first_row_period(raw, col_map, source_label, target_year, target_month):
    try:
        first_year = safe_int(raw[col_map['year']])
        first_month = safe_int(raw[col_map['month_alone']])
    except Exception:
        return
    if first_year != target_year or first_month != target_month:
        raise ValueError(
            f"The period that you are trying to Sync ({target_year}-{target_month:02d}) "
            f"doesn't match with the data's period ({first_year}-{first_month:02d}) [{source_label}]"
        )

def build_representative_item_map(item_net):
    """
    Builds the (line_code, brand_code) -> item_code map from the per-item net
    sales totals collected from the Sales sheet. The representative item of a
    line/brand is the one with the highest net sales; ties break to the lowest
    item code so the result is deterministic.
    """
    rep = {}
    for (line_code, brand_code, item_code), total in item_net.items():
        cur = rep.get((line_code, brand_code))
        if cur is None or total > cur[0] or (total == cur[0] and item_code < cur[1]):
            rep[(line_code, brand_code)] = (total, item_code)
    return {combo: v[1] for combo, v in rep.items()}

def resolve_representative_items_from_db(cursor, missing_combos, target_year, target_month):
    """
    Resolves (line_code, brand_code) combos that had no sales in the period:
      1) Items of that exact line/brand in Materials, ranked by historical
         net sales (all-time), tie -> lowest material_code.
      2) If the line/brand pair has no items in Materials, falls back to the
         brand: items of that brand (any line) ranked by their net sales of
         the last 12 months ending at the target period, tie -> lowest code.
    Returns ({combo: item_code}, {combo: 'line' | 'brand'}).
    """
    resolved = {}
    source = {}
    if not missing_combos:
        return resolved, source

    combos = sorted(missing_combos)

    # ---- Level 1: exact line/brand items in Materials ----
    line_codes = sorted(set(c[0] for c in combos if c[0]))
    if line_codes:
        ph = ','.join(['%s'] * len(line_codes))
        cursor.execute(
            f"SELECT line_code, brand_code, material_code FROM Materials WHERE line_code IN ({ph})",
            tuple(line_codes)
        )
        candidates = {}
        for line_code, brand_code, material_code in cursor.fetchall():
            candidates.setdefault((line_code, brand_code), []).append(material_code)

        all_items = sorted({m for lst in candidates.values() for m in lst})
        hist = {}
        if all_items:
            ph2 = ','.join(['%s'] * len(all_items))
            cursor.execute(
                f"SELECT material_code, SUM(Net_Sales) FROM Sales WHERE material_code IN ({ph2}) GROUP BY material_code",
                tuple(all_items)
            )
            hist = dict(cursor.fetchall())

        for combo in combos:
            items = sorted(candidates.get(combo, []))
            if not items:
                continue
            # max() returns the first element reaching the top key; iterating the
            # sorted (ascending) list makes ties resolve to the lowest code.
            resolved[combo] = max(items, key=lambda m: (hist.get(m) or 0.0,))
            source[combo] = 'line'

    # ---- Level 2: brand items ranked by the last 12 months of sales ----
    remaining = [c for c in combos if c not in resolved]
    if remaining:
        brand_codes = sorted(set(c[1] for c in remaining if c[1]))
        if brand_codes:
            ph = ','.join(['%s'] * len(brand_codes))
            cursor.execute(
                f"SELECT brand_code, material_code FROM Materials WHERE brand_code IN ({ph})",
                tuple(brand_codes)
            )
            brand_items = {}
            for brand_code, material_code in cursor.fetchall():
                brand_items.setdefault(brand_code, []).append(material_code)

            all_items = sorted({m for lst in brand_items.values() for m in lst})
            hist12 = {}
            if all_items:
                # 12 (Year_, Month_) pairs ending at the target period
                months = []
                y, m = target_year, target_month
                for _ in range(12):
                    months.append((y, m))
                    m -= 1
                    if m == 0:
                        m = 12
                        y -= 1
                row_ph = ','.join(['(%s,%s)'] * len(months))
                flat = [v for pair in months for v in pair]
                ph_items = ','.join(['%s'] * len(all_items))
                cursor.execute(
                    f"SELECT material_code, SUM(Net_Sales) FROM Sales "
                    f"WHERE material_code IN ({ph_items}) AND (Year_, Month_) IN ({row_ph}) "
                    f"GROUP BY material_code",
                    tuple(all_items + flat)
                )
                hist12 = dict(cursor.fetchall())

            for combo in remaining:
                items = sorted(brand_items.get(combo[1], []))
                if not items:
                    continue
                resolved[combo] = max(items, key=lambda m: (hist12.get(m) or 0.0,))
                source[combo] = 'brand'

    return resolved, source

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
            file_path = os.getenv('SALES_DAILY_PATH', DEFAULT_SALES_XLSX)
        else:
            file_path = os.getenv('SALES_MONTHLY_PATH', DEFAULT_SALES_XLSX)

    # Fallback to local workspace if file doesn't exist at the configured path
    if not os.path.exists(file_path):
        local_name = os.path.basename(file_path)
        if os.path.exists(local_name):
            print(f"File not found at {file_path}, falling back to local file {local_name}")
            file_path = local_name
        else:
            log_job_message(log_conn, f"Error: Sales file not found at {file_path} or current directory.")
            conn.close()
            sys.exit(1)

    # Detect source type: new multi-sheet Excel or legacy single-sheet CSV
    is_excel = os.path.splitext(file_path)[1].lower() in EXCEL_EXTS

    log_job_message(
        log_conn,
        f"Starting Sync Sales for period {target_year}-{target_month:02d} using file {file_path} "
        f"({'Excel sheets ' + SALES_SHEET_NAME + ' + ' + BUDGET_SHEET_NAME if is_excel else 'legacy CSV'})"
    )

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

    # Representative item mapping state (Excel mode only)
    item_net_stats = {}       # (line_code, brand_code, item_code) -> net sales of the period
    rep_map = {}              # (line_code, brand_code) -> representative item_code
    budget_missing = set()    # combos from the budget sheet not found in the sales map
    combo_names = {}          # (line_code, brand_code) -> (line_name, brand_name)
    skipped_sales_rows = [0]  # sales rows skipped due to empty item_code

    id_counter = {'next': max_sales_id}

    def next_id():
        id_counter['next'] += 1
        return id_counter['next']

    sales_records = []
    budget_records = []

    def collect_master_entities(f):
        """Registers missing master entities found in a parsed row."""
        if f['salesrep_code'] not in salesreps_cache:
            new_salesreps[f['salesrep_code']] = f['salesrep_name']
            salesreps_cache.add(f['salesrep_code'])

        if f['dc_code'] not in distcenters_cache:
            new_distcenters[f['dc_code']] = f['dc_name']
            distcenters_cache.add(f['dc_code'])

        if f['territory_code'] not in territories_cache:
            new_territories[f['territory_code']] = f['territory_name']
            territories_cache.add(f['territory_code'])

        if f['zone_code'] not in zones_cache:
            new_zones[f['zone_code']] = f['zone_name']
            zones_cache.add(f['zone_code'])

        if f['distch_code'] not in distchannels_cache:
            new_distchannels[f['distch_code']] = f['distch_name']
            distchannels_cache.add(f['distch_code'])

        if f['company_id'] not in companies_cache:
            new_companies[f['company_id']] = f['manufacturing_company']
            companies_cache.add(f['company_id'])

        if f['sector_code'] not in sectors_cache:
            new_sectors[f['sector_code']] = f['sector_name']
            sectors_cache.add(f['sector_code'])

        if f['category_code'] not in categories_cache:
            new_categories[f['category_code']] = f['category_name']
            categories_cache.add(f['category_code'])

        if f['subcategory_code'] not in subcategories_cache:
            new_subcategories[f['subcategory_code']] = f['subcategory_name']
            subcategories_cache.add(f['subcategory_code'])

        if f['line_code'] not in lines_cache:
            new_lines[f['line_code']] = f['line_name']
            lines_cache.add(f['line_code'])

        if f['subline_code'] not in sublines_cache:
            new_sublines[f['subline_code']] = f['subline_name']
            sublines_cache.add(f['subline_code'])

        if f['brand_code'] not in brands_cache:
            new_brands[f['brand_code']] = f['brand_name']
            brands_cache.add(f['brand_code'])

        if f['subbrand_code'] not in subbrands_cache:
            new_subbrands[f['subbrand_code']] = f['subbrand_name']
            subbrands_cache.add(f['subbrand_code'])

        # Layer 2 entities. Budget rows come without item, so only rows with a
        # real item can create Materials entries.
        if f['material_code'] and f['material_code'] not in materials_cache:
            new_materials[f['material_code']] = {
                'material_name': f['material_name'],
                'category_code': f['category_code'],
                'subcategory_code': f['subcategory_code'],
                'line_code': f['line_code'],
                'subline_code': f['subline_code'],
                'brand_code': f['brand_code'],
                'subbrand_code': f['subbrand_code'],
                'sector_code': f['sector_code'],
                'company_id': f['company_id']
            }
            materials_cache.add(f['material_code'])

        if f['customer_code'] and f['customer_code'] not in customers_cache:
            new_customers[f['customer_code']] = {
                'cust_name': f['customer_name'],
                'cust_street': f['customer_address'],
                'cust_city': f['city'],
                'cust_state': f['state'].strip()[:2].upper(),
                'cust_salesof': f['sales_office_code'],
                'cust_channel': f['distch_code'],
                'cust_salesdistr': f['zone_code'],
                'cust_Territory_ID': f['territory_code'],
                'cust_salesrep_code': f['salesrep_code']
            }
            customers_cache.add(f['customer_code'])

    def parse_row_fields(raw, col_map, row_num, source_label):
        """
        Parses one raw row (CSV list or Excel tuple) into a normalized field dict.
        Returns None for rows that cannot be parsed (empty/footer rows).
        Raises ValueError when the row period doesn't match the target period.
        """
        # Row period validation. Rows without a parsable period are skipped.
        try:
            r_year = safe_int(raw[col_map['year']])
            r_month = safe_int(raw[col_map['month_alone']])
        except Exception:
            return None
        if r_year == 0 or r_month == 0:
            return None
        if r_year != target_year or r_month != target_month:
            raise ValueError(
                f"The period that you are trying to Sync doesn't match with the data's period "
                f"({r_year}-{r_month:02d}), {source_label} row number: {row_num}"
            )

        # Parse Date
        day_val = parse_row_day(raw[col_map['day']]) if 'day' in col_map else 0
        if 1 <= day_val <= 31:
            row_date = datetime(target_year, target_month, day_val, 0, 0, 0)
        else:
            row_date = NO_DATE

        # Extract fields
        f = {
            'row_date': row_date,
            'salesrep_code': safe_int(raw[col_map['sales_rep_code']]),
            'salesrep_name': sval(raw[col_map['sales_rep_name']]),
            'shipping_point': sval(raw[col_map['shipping_point']]),
            'dc_code': sval(raw[col_map['distribution_center_code']]),
            'dc_name': sval(raw[col_map['distribution_center']]),
            'territory_code': sval(raw[col_map['territory_code']]),
            'territory_name': sval(raw[col_map['territory']]),
            'zone_code': sval(raw[col_map['zone_code']]),
            'zone_name': sval(raw[col_map['zone']]),
            'distch_code': sval(raw[col_map['distribution_channel_code']]),
            'distch_name': sval(raw[col_map['distribution_channel']]),
            'payer_code': sval(raw[col_map['payer_code']]),
            'hierarchy_cust': sval(raw[col_map['jerarquia_clientes']]),
            'format_level_i': sval(raw[col_map['format_level_i']]),
            'format_level_ii': sval(raw[col_map['format_level_ii']]),
            'customer_code': sval(raw[col_map['customer_code']]),
            'customer_name': sval(raw[col_map['customer_name']]),
            'customer_address': sval(raw[col_map['customer_address']]),
            'city': sval(raw[col_map['city']]),
            'state': sval(raw[col_map['state']]),
            'sales_office_code': sval(raw[col_map['sales_office_code']]),
            'company_id': sval(raw[col_map['manufacturing_company_code']]),
            'manufacturing_company': sval(raw[col_map['manufacturing_company']]),
            'sector_code': sval(raw[col_map['division_code']]),
            'sector_name': sval(raw[col_map['division']]),
            'material_code': sval(raw[col_map['item_code']]),
            'material_name': sval(raw[col_map['item_name']]),
            'category_code': sval(raw[col_map['category_code']]),
            'category_name': sval(raw[col_map['category']]),
            'subcategory_code': sval(raw[col_map['subcategory_code']]),
            'subcategory_name': sval(raw[col_map['subcategory']]),
            'line_code': sval(raw[col_map['line_code']]),
            'line_name': sval(raw[col_map['product_line']]),
            'subline_code': sval(raw[col_map['subline_code']]),
            'subline_name': sval(raw[col_map['product_subline']]),
            'brand_code': sval(raw[col_map['brand_code']]),
            'brand_name': sval(raw[col_map['brand']]),
            'subbrand_code': sval(raw[col_map['sub_brand_code']]),
            'subbrand_name': sval(raw[col_map['sub_brand']]),
            'invoice_type': sval(raw[col_map['invoice_type']]),
            'bill_type': sval(raw[col_map['bill_type']]),
            'invoice': sval(raw[col_map['invoice']]),
            'po_number': sval(raw[col_map['po_number']]),
            'gross_sales': safe_num(raw[col_map['gross_sales_usd']]),
            'discounts': safe_num(raw[col_map['discounts_usd']]),
            'returns': safe_num(raw[col_map['returns_usd']]),
            'net_sales': safe_num(raw[col_map['net_sales_usd']]),
            'sales_units': safe_num(raw[col_map['sales_units_un']]),
            'sales_kgs': safe_num(raw[col_map['sales_kilos_kg']]),
            'sales_cases': safe_num(raw[col_map['sales_cases']]),
            'sales_eq_cases': safe_num(raw[col_map['sales_eq_cases']]),
            'budget_net': safe_num(raw[col_map['ppto_neto_usd']]),
            'budget_kgs': safe_num(raw[col_map['ppto_neto_kilos']]),
            'budget_cases': safe_num(raw[col_map['ppto_neto_unidades']]),
            'standard_designation': sval(raw[col_map['standard_designation']]),
            'linebrand': sval(raw[col_map['linea_marca']]),
            'type_position': sval(raw[col_map['codigo_tipo_de_posicion']]),
            'quota_net_usd': safe_num(raw[col_map['quota_neto_usd']]),
            'quota_net_units': safe_num(raw[col_map['quota_neto_unidades']]),
            'cust_group2_code': sval(raw[col_map['customer_group_2_code']]),
            'cust_group2': sval(raw[col_map['customer_group_2']]),
            'cust_group3_code': sval(raw[col_map['customer_group_3_code']]),
            'cust_group3': sval(raw[col_map['customer_group_3']]),
            'cust_group4_code': sval(raw[col_map['customer_group_4_code']]),
            'cust_group4': sval(raw[col_map['customer_group_4']]),
            'business': sval(raw[col_map['business']]),
            'kind_of_sales': sval(raw[col_map['kind_of_sale']]),
            'territory_group': sval(raw[col_map['territory_group']]),
            'division_cusa': sval(raw[col_map['division_cusa']]),
            'cost_usd': safe_num(raw[col_map['cost_usd']]),
        }
        return f

    def make_record(f, item_code):
        """Builds the Sales table insert tuple (ID placeholder, assigned on finalize)."""
        return (
            0, target_year, target_month, f['row_date'], f['salesrep_code'], f['shipping_point'], f['dc_code'],
            f['payer_code'], f['hierarchy_cust'], f['format_level_i'], f['format_level_ii'], f['customer_code'],
            f['territory_code'], f['zone_code'], f['distch_code'], f['company_id'], f['manufacturing_company'],
            f['sector_code'], item_code, f['invoice_type'], f['bill_type'], f['invoice'], f['po_number'],
            f['gross_sales'], f['discounts'], f['returns'], f['net_sales'], f['sales_units'], f['sales_kgs'],
            f['sales_cases'], f['sales_eq_cases'], f['budget_net'], f['budget_kgs'], f['budget_cases'],
            f['standard_designation'], f['linebrand'], f['type_position'], f['quota_net_usd'], f['quota_net_units'],
            f['cust_group2_code'], f['cust_group2'], f['cust_group3_code'], f['cust_group3'],
            f['cust_group4_code'], f['cust_group4'], f['business'], f['kind_of_sales'], f['territory_group'],
            f['division_cusa'], f['cost_usd']
        )

    try:
        if is_excel:
            print("Opening Excel workbook (this may take a few minutes)...")
            wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
            try:
                if SALES_SHEET_NAME not in wb.sheetnames or BUDGET_SHEET_NAME not in wb.sheetnames:
                    raise ValueError(
                        f"Workbook must contain sheets '{SALES_SHEET_NAME}' and '{BUDGET_SHEET_NAME}'. "
                        f"Sheets found: {wb.sheetnames}"
                    )
                ws_sales = wb[SALES_SHEET_NAME]
                ws_budget = wb[BUDGET_SHEET_NAME]

                col_map_sales = read_sheet_header(ws_sales, SALES_SHEET_NAME)
                validate_required_columns(col_map_sales, REQUIRED_FIELDS_SALES_SHEET, SALES_SHEET_NAME)
                col_map_budget = read_sheet_header(ws_budget, BUDGET_SHEET_NAME)
                validate_required_columns(col_map_budget, REQUIRED_FIELDS_BUDGET_SHEET, BUDGET_SHEET_NAME)

                width_sales = max(col_map_sales.values()) + 1
                width_budget = max(col_map_budget.values()) + 1

                # ---------- Pass 1: Sales sheet ----------
                print(f"Processing {SALES_SHEET_NAME} rows in memory...")

                def handle_sales_row(raw, row_num):
                    f = parse_row_fields(raw, col_map_sales, row_num, SALES_SHEET_NAME)
                    if f is None:
                        return
                    collect_master_entities(f)
                    if f['material_code']:
                        # Sales table requires item_code
                        sales_records.append(make_record(f, f['material_code']))
                        combo_key = (f['line_code'], f['brand_code'], f['material_code'])
                        item_net_stats[combo_key] = item_net_stats.get(combo_key, 0.0) + f['net_sales']
                    else:
                        skipped_sales_rows[0] += 1

                it_sales = ws_sales.iter_rows(min_row=2, values_only=True)
                first_raw = next(it_sales, None)
                if first_raw is not None:
                    first_raw = pad_row(first_raw, width_sales)
                    validate_first_row_period(first_raw, col_map_sales, SALES_SHEET_NAME, target_year, target_month)
                    handle_sales_row(first_raw, 2)
                    for row_num, raw in enumerate(it_sales, start=3):
                        handle_sales_row(pad_row(raw, width_sales), row_num)

                # Build the representative item map from the sales of the period
                rep_map = build_representative_item_map(item_net_stats)

                # ---------- Pass 2: Budget sheet ----------
                print(f"Processing {BUDGET_SHEET_NAME} rows in memory...")

                def handle_budget_row(raw, row_num):
                    f = parse_row_fields(raw, col_map_budget, row_num, BUDGET_SHEET_NAME)
                    if f is None:
                        return
                    collect_master_entities(f)
                    combo = (f['line_code'], f['brand_code'])
                    combo_names.setdefault(combo, (f['line_name'], f['brand_name']))
                    item_code = rep_map.get(combo)
                    if item_code is None:
                        budget_missing.add(combo)
                    # item_code may be None until the DB fallback resolves it;
                    # the combo is kept so the finalize step can apply the fix.
                    budget_records.append((combo, make_record(f, item_code)))

                it_budget = ws_budget.iter_rows(min_row=2, values_only=True)
                first_raw = next(it_budget, None)
                if first_raw is not None:
                    first_raw = pad_row(first_raw, width_budget)
                    validate_first_row_period(first_raw, col_map_budget, BUDGET_SHEET_NAME, target_year, target_month)
                    handle_budget_row(first_raw, 2)
                    for row_num, raw in enumerate(it_budget, start=3):
                        handle_budget_row(pad_row(raw, width_budget), row_num)
            finally:
                wb.close()
        else:
            # ---------- Legacy CSV source (single sheet, budget rows include item_code) ----------
            csv_rows = []
            try:
                with open(file_path, mode='r', encoding='latin1') as fh:
                    reader = csv.reader(fh)
                    header = next(reader)
                    col_map_csv = {name: idx for idx, name in enumerate(normalize_header(h) for h in header)}
                    validate_required_columns(col_map_csv, REQUIRED_FIELDS_CSV, 'CSV file')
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

            validate_first_row_period(csv_rows[0], col_map_csv, 'CSV file', target_year, target_month)

            print("Processing CSV rows in memory...")
            for idx, row in enumerate(csv_rows):
                f = parse_row_fields(row, col_map_csv, idx + 2, 'CSV')
                if f is None:
                    continue
                collect_master_entities(f)
                sales_records.append(make_record(f, f['material_code']))
    except ValueError as e:
        log_job_message(log_conn, f"Error: {e}")
        conn.close()
        sys.exit(1)
    except Exception as e:
        import traceback
        traceback.print_exc()
        log_job_message(log_conn, f"Error processing sales file: {e}")
        conn.close()
        sys.exit(1)

    # Resolve budget combos that had no sales in the period using the master data
    db_resolved = {}
    db_source = {}
    if budget_missing:
        cursor = conn.cursor()
        try:
            db_resolved, db_source = resolve_representative_items_from_db(
                cursor, budget_missing, target_year, target_month
            )
        finally:
            cursor.close()
        if db_resolved:
            rep_map.update(db_resolved)

    # Finalize budget records: apply the DB-resolved representative items, drop
    # rows whose line/brand combo could not be resolved, and assign final IDs.
    final_budget_records = []
    skipped_budget_rows = 0
    for combo, rec in budget_records:
        item_code = rec[18] if rec[18] is not None else rep_map.get(combo)
        if not item_code:
            skipped_budget_rows += 1
            continue
        final_budget_records.append((next_id(),) + rec[1:18] + (item_code,) + rec[19:])

    # Sales records: assign final IDs (budget records were already assigned above)
    sales_records = [(next_id(),) + rec[1:] for rec in sales_records]

    # Report unresolved combos for traceability
    unresolved_combos = sorted(set(budget_missing) - set(db_resolved))
    for combo in unresolved_combos:
        line_name, brand_name = combo_names.get(combo, ('', ''))
        log_job_message(
            log_conn,
            f"Warning: no representative item found for line/brand '{combo[0]}' ({line_name}) / "
            f"'{combo[1]}' ({brand_name}). Its budget rows will be skipped."
        )

    print("Collected new entities to insert:")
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
    print(f"  Budget Rows: {len(final_budget_records)}")

    if skipped_sales_rows[0]:
        print(f"  WARNING: {skipped_sales_rows[0]} sales rows skipped (empty item_code).")
    if skipped_budget_rows:
        print(f"  WARNING: {skipped_budget_rows} budget rows skipped (no representative item for their line/brand).")

    if not sales_records and not final_budget_records:
        log_job_message(log_conn, "Error: No data to Sync.")
        conn.close()
        sys.exit(1)

    # Representative item mapping audit trail
    if is_excel and rep_map:
        src_tag = {combo: ('[materials line/brand]' if s == 'line' else '[brand sales 12m]') for combo, s in db_source.items()}
        print("Representative item map (line_code | brand_code -> item_code):")
        for combo in sorted(rep_map):
            print(f"  {combo[0]} | {combo[1]} -> {rep_map[combo]} {src_tag.get(combo, '')}")
        brand_resolved = sum(1 for s in db_source.values() if s == 'brand')
        line_resolved = len(db_resolved) - brand_resolved
        log_job_message(
            log_conn,
            f"Budget representative items: {len(rep_map)} line/brand combos resolved "
            f"({len(rep_map) - len(db_resolved)} from sales of the period, "
            f"{line_resolved} from Materials master, {brand_resolved} from brand sales of the last 12 months)."
        )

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
        all_records = sales_records + final_budget_records
        batch_size = 5000
        for i in range(0, len(all_records), batch_size):
            batch = all_records[i:i+batch_size]
            cursor.executemany(sales_insert_sql, batch)

        print(f"Successfully inserted {len(all_records)} rows into Sales.")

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
    # Flush stdout line-by-line so the redirected log files (daily/monthly .bat)
    # show progress in real time instead of buffering everything until exit.
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, ValueError):
        pass

    parser = argparse.ArgumentParser(description="Synchronize CPower Sales (Excel or legacy CSV) to MySQL Database.")
    parser.add_argument("mode", choices=["current_month", "last_month"], help="Run mode for current month or last month closure.")
    parser.add_argument("--file", help="Path to the Sales file: Excel workbook (CPower_Sales_EndofMonth.xlsx) or legacy CSV (optional override).")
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
