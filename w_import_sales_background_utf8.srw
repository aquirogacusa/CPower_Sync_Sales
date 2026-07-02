$PBExportHeader$w_import_sales_background.srw
forward
global type w_import_sales_background from w_plantilla
end type
type hpb_1 from hprogressbar within w_import_sales_background
end type
type st_1 from statictext within w_import_sales_background
end type
type sle_stat from singlelineedit within w_import_sales_background
end type
type dw_1 from u_datawindow within w_import_sales_background
end type
type ddlb_month from dropdownlistbox within w_import_sales_background
end type
type st_2 from statictext within w_import_sales_background
end type
type st_3 from statictext within w_import_sales_background
end type
type st_4 from statictext within w_import_sales_background
end type
type ddlb_year from dropdownlistbox within w_import_sales_background
end type
type dw_materials from u_datawindow within w_import_sales_background
end type
type gb_1 from groupbox within w_import_sales_background
end type
type ds_max_sales from u_datastore within w_import_sales_background
end type
type ds_sales_3months from u_datastore within w_import_sales_background
end type
type ds_companies from u_datastore within w_import_sales_background
end type
type ds_sales from u_datastore within w_import_sales_background
end type
type ds_subbrands from u_datastore within w_import_sales_background
end type
type ds_brands from u_datastore within w_import_sales_background
end type
type ds_sublines from u_datastore within w_import_sales_background
end type
type ds_lines from u_datastore within w_import_sales_background
end type
type ds_subcategories from u_datastore within w_import_sales_background
end type
type ds_categories from u_datastore within w_import_sales_background
end type
type ds_materials from u_datastore within w_import_sales_background
end type
type ds_sectors from u_datastore within w_import_sales_background
end type
type ds_distchannels from u_datastore within w_import_sales_background
end type
type ds_zones from u_datastore within w_import_sales_background
end type
type ds_territories from u_datastore within w_import_sales_background
end type
type ds_distcenters from u_datastore within w_import_sales_background
end type
type ds_salesreps from u_datastore within w_import_sales_background
end type
type ds_customers from u_datastore within w_import_sales_background
end type
end forward

global type w_import_sales_background from w_plantilla
integer width = 4709
integer height = 3724
string title = "Sync Sales"
windowstate windowstate = maximized!
boolean toolbarvisible = false
boolean resize_data_nototal = true
boolean big_icons = true
hpb_1 hpb_1
st_1 st_1
sle_stat sle_stat
dw_1 dw_1
ddlb_month ddlb_month
st_2 st_2
st_3 st_3
st_4 st_4
ddlb_year ddlb_year
dw_materials dw_materials
gb_1 gb_1
ds_max_sales ds_max_sales
ds_sales_3months ds_sales_3months
ds_companies ds_companies
ds_sales ds_sales
ds_subbrands ds_subbrands
ds_brands ds_brands
ds_sublines ds_sublines
ds_lines ds_lines
ds_subcategories ds_subcategories
ds_categories ds_categories
ds_materials ds_materials
ds_sectors ds_sectors
ds_distchannels ds_distchannels
ds_zones ds_zones
ds_territories ds_territories
ds_distcenters ds_distcenters
ds_salesreps ds_salesreps
ds_customers ds_customers
end type
global w_import_sales_background w_import_sales_background

type variables
u_pipeline ii_pipe
long vi_year, vi_month

datetime vi_f1_last_3_months, vi_f2_last_3_months

string vi_stringparm
end variables

forward prototypes
public function boolean of_sync ()
public function boolean of_new_customer (long v_row)
public function boolean of_new_salesrep (long v_row)
public function boolean of_new_distcenter (long v_row)
public function boolean of_new_territory (long v_row)
public function boolean of_new_zone (long v_row)
public function boolean of_new_distchannel (long v_row)
public function boolean of_new_sector (long v_row)
public function boolean of_new_material (long v_row)
public function boolean of_new_category (long v_row)
public function boolean of_new_subcategory (long v_row)
public function boolean of_new_line (long v_row)
public function boolean of_new_subline (long v_row)
public function boolean of_new_brand (long v_row)
public function boolean of_new_subbrand (long v_row)
public function boolean of_new_company (long v_row)
public subroutine of_get_dates_last_3_months ()
public function boolean of_update_customers ()
public function boolean of_new_company_m (string v_company_id, string v_company_name)
public function boolean of_new_category_m (string v_category_code, string v_category_name)
public function boolean of_new_subcategory_m (string v_subcategory_code, string v_subcategory_name)
public function boolean of_new_line_m (string v_line_code, string v_line_name)
public function boolean of_new_subline_m (string v_subline_code, string v_subline_name)
public function boolean of_new_brand_m (string v_brand_code, string v_brand_name)
public function boolean of_new_subbrand_m (string v_subbrand_code, string v_subbrand_name)
public function boolean of_materials_refresh ()
end prototypes

public function boolean of_sync ();long i, v_row, v_rowcount, v_year, v_month, v_day, v_find, v_salesrep_code, v_max_id
datetime v_date
int v_ret
string v_supl_id, v_customer_code, v_payer_code, v_dc_code, v_territory_id, v_zone_code, v_distch_code, v_sector_code, v_material_code, v_company_id, v_manufacturing_company
pipeline v_upipe
transaction sqlca2
sqlca2 = create transaction
double v_net_sales = 0



choose case vi_stringparm
	case "current_month"
		vi_year = year(today())
		vi_month = month(today())
	case "last_month"
		vi_month = month(today()) - 1
		if vi_month = 0 then
			vi_month = 12
			vi_year = year(today()) - 1
		Else
			vi_year = year(today())
		End if
End choose

/// Temporal sobre demanda
vi_year = 2026
vi_month = 1

		
if dw_data.rowcount() > 0 then
	v_year = long(trim(dw_data.getitemstring(1,"year")))
	v_month = long(trim(dw_data.getitemstring(1,"month_alone")))
	
	if vi_year <> v_year and vi_month <> v_month then
		gf_log_insert("Import Sales","Error: The period that you are trying to Sync doesn't match with the data's period")
		halt close
		return false
	End if
Else
	gf_log_insert("Import Sales","Error: No data to Sync.")
	halt close	
	return false	
End if





//sle_stat.text = "Retrieving Sales........"
//ds_sales.retrieve(vi_year,vi_month)

sle_stat.text = "Retrieving Master Data........"
ds_customers.retrieve()
ds_salesreps.retrieve()
ds_distcenters.retrieve()
ds_territories.retrieve()
ds_zones.retrieve()
ds_distchannels.retrieve()
ds_sectors.retrieve()
ds_materials.retrieve()
ds_categories.retrieve()
ds_subcategories.retrieve()
ds_lines.retrieve()
ds_sublines.retrieve()
ds_brands.retrieve()
ds_subbrands.retrieve()
ds_companies.retrieve()

sle_stat.text = "Deleting Sales to Replace........"

Delete from Sales
Where Year_ = :vi_year
and Month_ = :vi_month;

if sqlca.sqlcode = -1 then
	rollback;
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)	
    halt close
	return false
End if

//ds_sales.of_deleterows()
//if ds_sales.update() = -1 then
//	sle_stat.text = "Error....."
//	rollback;
//	ds_sales.of_errmsg()
//	return false
//End if
//
v_rowcount = dw_data.rowcount()

hpb_1.maxposition = v_rowcount
hpb_1.position = 10

sle_stat.text = "Copying Sales.........."

ds_max_sales.retrieve()
if ds_max_sales.rowcount() > 0 then
	v_max_id = ds_max_sales.getitemnumber(1,"max")
Else
	rollback;
	ds_max_sales.of_errmsg()
	return false
	halt close
End if

//
////// Sequence
//select MAX(ID)
//into :v_max_id
//from Sales;
//
//if sqlca.sqlcode = -1 then
//	rollback;
//	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
//	halt close
////	gf_errmsg(sqlca,true)
//	return false
//End if
//
ds_sales.reset()

for i = 1 to v_rowcount
	
	if i = v_rowcount then
		if gf_isnull(trim(dw_data.getitemstring(i,"year"))) then
			continue
		End if
	End if
		
	v_max_id++
	v_row = ds_sales.insertrow(0)
	ds_sales.setitem(v_row,"id",v_max_id)
	v_year = long(trim(dw_data.getitemstring(i,"year")))
	v_month = long(trim(dw_data.getitemstring(i,"month_alone")))
	if vi_year <> v_year and vi_month <> v_month then
//		msg("The period that you are trying to Sync doesn't match with the data's period, row number: "+string(i),3)
		rollback;
		gf_log_insert("Import Sales","Error: The period that you are trying to Sync doesn't match with the data's period, row number: "+string(i))
		halt close
		return false
	End if	
	
	v_day = long(right( trim(dw_data.getitemstring(i,"day_")),2))   
	ds_sales.setitem(v_row,"year_",v_year)
	ds_sales.setitem(v_row,"month_",v_month)
	v_date = datetime(date(v_year,v_month, v_day),time(0,0,0))
	ds_sales.setitem(v_row,"date_",v_date  )	
	// Check if sales rep exists
	v_salesrep_code = long( trim(dw_data.getitemstring(i,"sales_rep_code")) )
	v_find = 0 
	v_find = ds_salesreps.find( "salesrep_code = "+string(v_salesrep_code),1,ds_salesreps.rowcount())
	if v_find = 0 then
		if not of_new_salesrep(i) then
			rollback;
			gf_log_insert("Import Sales","Error: Creating new Sales Rep")
			halt close
			return false
		End if
	End if
	ds_sales.setitem(v_row,"salesrep_code",v_salesrep_code)
	ds_sales.setitem(v_row,"shipping_point",trim(dw_data.getitemstring(i,"shipping_point")) )	
	// Check if the Dist Center exists
	v_dc_code = trim(dw_data.getitemstring(i,"dc_code"))
	v_find = 0 
	v_find = ds_distcenters.find("dc_code = '"+v_dc_code+"'",1,ds_distcenters.rowcount())
	if v_find = 0 then
		if not of_new_distcenter(i) then
			rollback;
			gf_log_insert("Import Sales","Error: Creating new Dist Center")
			halt close
			return false
		End if
	End if
	ds_sales.setitem(v_row,"dc_code",v_dc_code)	
	
	// Check if the Territory exists
	v_territory_id =  trim(dw_data.getitemstring(i,"territory_code"))
	v_find = 0 
	v_find = ds_territories.find("territory_id = '"+v_territory_id+"'",1,ds_territories.rowcount())
	if v_find = 0 then
		if not of_new_territory(i) then
			rollback;
			gf_log_insert("Import Sales","Error: Creating new territory")
			halt close
			return false
		End if
	End if
	ds_sales.setitem(v_row,"territory_code", v_territory_id)		
	
	// Check if the Zone exists
	v_zone_code = trim(dw_data.getitemstring(i,"zone_code")) 
	v_find = 0
	v_find = ds_zones.find("zone_code = '"+v_zone_code+"'",1,ds_zones.rowcount())
	if v_find = 0 then
		if not of_new_zone(i) then
			rollback;
			gf_log_insert("Import Sales","Error: Creating new Zone")
			halt close
			return false
		End if
	End if
	ds_sales.setitem(v_row,"zone_code", v_zone_code )	
	
	// Check if the Dist Channel exists
	v_distch_code = trim(dw_data.getitemstring(i,"dchannel_code"))
	v_find = 0 
	v_find = ds_distchannels.find("distch_code ='"+v_distch_code+"'",1,ds_distchannels.rowcount())
	if v_find = 0 then
		if not of_new_distchannel(i) then
			rollback;
			gf_log_insert("Import Sales","Error: Creating new Dist Channel")
			halt close
			return false
		End if
	End if
	ds_sales.setitem(v_row,"distch_code", v_distch_code )		
	
	v_payer_code = trim(dw_data.getitemstring(i,"payer_code"))
	ds_sales.setitem(v_row,"payer_code",  v_payer_code )	
	ds_sales.setitem(v_row,"hierarchy_cust", trim(dw_data.getitemstring(i,"jerarquia_clientes")) )	
	ds_sales.setitem(v_row,"format_level_i", trim(dw_data.getitemstring(i,"format_level_i")) )		
	ds_sales.setitem(v_row,"format_level_ii", trim(dw_data.getitemstring(i,"format_level_ii")) )			
	// Check if the Customers exists
	v_customer_code = trim(dw_data.getitemstring(i,"customer_code"))
	v_find = 0
    v_find = ds_customers.find("cust_id = '"+v_customer_code+"'",1,ds_customers.rowcount())
	if v_find = 0 then
		if not of_new_customer(i) then
			rollback;
			gf_log_insert("Import Sales","Error: Creating new Customer")
			halt close
			return false
		End if
	End if
	ds_sales.setitem(v_row,"customer_code", v_customer_code )
	// Check if Company exists
	v_company_id = trim(dw_data.getitemstring(i,"manufacturing_company_code"))
	v_manufacturing_company =  trim(dw_data.getitemstring(i,"manufacturing_company"))
	v_manufacturing_company = Replace (v_manufacturing_company, POS(v_manufacturing_company, "'"), 1, "'")
	v_find = 0 
	v_find = ds_companies.find("company_id = '"+v_company_id+"'",1,ds_companies.rowcount())
	if v_find = 0 then
		if not of_new_company(i) then
			rollback;
			gf_log_insert("Import Sales","Error: Creating new Company")
			halt close
			return false
		End if
	Else
		v_company_id = trim(dw_data.getitemstring(i,"manufacturing_company_code"))
	End if	
	ds_sales.setitem(v_row,"company_id", v_company_id)		
	ds_sales.setitem(v_row,"manufacturing_company", trim(dw_data.getitemstring(i,"manufacturing_company")))			
	// Check if the Sector exists
	v_sector_code =  trim(dw_data.getitemstring(i,"division_code"))
	v_find = 0 
	v_find = ds_sectors.find("sector_code = '"+v_sector_code+"'",1,ds_sectors.rowcount())
	if v_find = 0 then
		if not of_new_sector(i) then
			rollback;
			gf_log_insert("Import Sales","Error: Creating new Sector")
			halt close
			return false
		End if
	End if
	ds_sales.setitem(v_row,"sector_code",v_sector_code )	
	
	// Check if the Material exists
	v_material_code =  trim(dw_data.getitemstring(i,"item_code"))
	ds_sales.setitem(v_row,"material_code",v_material_code )	
	v_find = 0 
	v_find = ds_materials.find("material_code = '"+v_material_code+"'",1,ds_materials.rowcount())
	if v_find = 0 then
		if not of_new_material(i) then
			rollback;
			gf_log_insert("Import Sales","Error: Creating new Material")
			halt close
			return false
		End if
	End if
	ds_sales.setitem(v_row,"invoice_type", trim(dw_data.getitemstring(i,"invoice_type")) )		
	ds_sales.setitem(v_row,"bill_type", trim(dw_data.getitemstring(i,"bill_type")) )		
	ds_sales.setitem(v_row,"invoice", trim(dw_data.getitemstring(i,"invoice")) )		
	ds_sales.setitem(v_row,"po_number", trim(dw_data.getitemstring(i,"po_number")) )			
	ds_sales.setitem(v_row,"gross_sales", gf_nvl(dw_data.getitemnumber(i,"gross_sales_usd"),0) )			
	ds_sales.setitem(v_row,"discounts", gf_nvl(dw_data.getitemnumber(i,"discounts_usd"),0) )		
	ds_sales.setitem(v_row,"returns", gf_nvl(dw_data.getitemnumber(i,"returns_usd"),0) )	
	v_net_sales = v_net_sales + gf_nvl(dw_data.getitemnumber(i,"net_sales_usd"),0) 
	ds_sales.setitem(v_row,"net_sales", gf_nvl(dw_data.getitemnumber(i,"net_sales_usd"),0) )		
	ds_sales.setitem(v_row,"sales_units", gf_nvl(dw_data.getitemnumber(i,"sales_units"),0) )	
	ds_sales.setitem(v_row,"sales_kgs", gf_nvl(dw_data.getitemnumber(i,"sales_kilos"),0) )		
	ds_sales.setitem(v_row,"sales_cases", gf_nvl(dw_data.getitemnumber(i,"sales_cases"),0) )		
	ds_sales.setitem(v_row,"sales_eq_cases", gf_nvl(dw_data.getitemnumber(i,"sales_eq_cases"),0) )		
	ds_sales.setitem(v_row,"budget_net", gf_nvl(dw_data.getitemnumber(i,"ppto_neto_usd"),0) )			
	ds_sales.setitem(v_row,"budget_kgs", gf_nvl(dw_data.getitemnumber(i,"ppto_neto_kilos"),0) )		
	ds_sales.setitem(v_row,"budget_cases", gf_nvl(dw_data.getitemnumber(i,"ppto_neto_unidades"),0) )				
	/// New fields
	ds_sales.setitem(v_row,"sales_eq_cases", gf_nvl(dw_data.getitemnumber(i,"sales_eq_cases"),0) )
	ds_sales.setitem(v_row,"standard_designation", gf_nvl(dw_data.getitemstring(i,"standard_designation"),"") )
	ds_sales.setitem(v_row,"linebrand", gf_nvl(dw_data.getitemstring(i,"linea_marca"),"") )	
	ds_sales.setitem(v_row,"type_position", gf_nvl(dw_data.getitemstring(i,"tipo_posicion"),"") )	
	ds_sales.setitem(v_row,"Quota_Net_USD", gf_nvl(dw_data.getitemnumber(i,"Quota_Net_USD"),0) )	
	ds_sales.setitem(v_row,"Quota_Net_Units", gf_nvl(dw_data.getitemnumber(i,"Quota_Net_Units"),0) )
	ds_sales.setitem(v_row,"Cust_Group2_Code", gf_nvl(dw_data.getitemstring(i,"Cust_Group2_Code"),"") )		
	ds_sales.setitem(v_row,"Cust_Group2", gf_nvl(dw_data.getitemstring(i,"Cust_Group2"),"") )			
	ds_sales.setitem(v_row,"Cust_Group3_Code", gf_nvl(dw_data.getitemstring(i,"Cust_Group3_Code"),"") )		
	ds_sales.setitem(v_row,"Cust_Group3", gf_nvl(dw_data.getitemstring(i,"Cust_Group3"),"") )			
	ds_sales.setitem(v_row,"Cust_Group4_Code", gf_nvl(dw_data.getitemstring(i,"Cust_Group4_Code"),"") )		
	ds_sales.setitem(v_row,"Cust_Group4", gf_nvl(dw_data.getitemstring(i,"Cust_Group4"),"") )			
	ds_sales.setitem(v_row,"Business", gf_nvl(dw_data.getitemstring(i,"Business"),"") )				
	ds_sales.setitem(v_row,"Kind_of_Sales", gf_nvl(dw_data.getitemstring(i,"Kind_of_Sales"),"") )					
	ds_sales.setitem(v_row,"Territory_Group", gf_nvl(dw_data.getitemstring(i,"Territory_Group"),"") )						
	ds_sales.setitem(v_row,"Division_CUSA", gf_nvl(dw_data.getitemstring(i,"Division_CUSA"),"") )
	ds_sales.setitem(v_row,"cost_usd", gf_nvl(dw_data.getitemnumber(i,"cost_usd"),"") )	
	
	hpb_1.position = i
Next

if ds_sales.update() = -1 then
	sle_stat.text = "Error....."
	rollback;
//	ds_sales.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

commit;
gf_log_insert("Import Sales","Message: Sync Completed!")

if not of_update_customers() then
	rollback;
	gf_log_insert("Import Sales","Error: Updating Customers")
	halt close
	return false
End if

if not of_materials_refresh() then
	rollback;
	gf_log_insert("Import Sales","Error: Refreshing Materials")
	halt close
	return false
End if

commit;


halt close


return true

end function

public function boolean of_new_customer (long v_row);string v_cust_id, v_cust_name, v_cust_street, v_cust_city, v_cust_state, v_cust_salesof, &
v_cust_channel, v_cust_salesdistr, v_cust_Territory_ID
long v_cust_salesrep_code, v_newrow

v_cust_id = trim(dw_data.getitemstring(v_row,"customer_code"))
v_cust_name =  trim(dw_data.getitemstring(v_row,"customer_name"))
v_cust_street = trim(dw_data.getitemstring(v_row,"customer_address"))
v_cust_city = trim(dw_data.getitemstring(v_row,"city"))
v_cust_state = trim(dw_data.getitemstring(v_row,"state"))
v_cust_salesof = trim(dw_data.getitemstring(v_row,"sales_office_code"))
v_cust_channel = trim(dw_data.getitemstring(v_row,"dchannel_code"))
v_cust_salesrep_code = long(dw_data.getitemstring(v_row,"sales_rep_code"))
v_cust_salesdistr = trim(dw_data.getitemstring(v_row,"zone_code"))
v_cust_Territory_ID = trim(dw_data.getitemstring(v_row,"territory_code")) 

v_newrow = ds_customers.insertrow(0)
ds_customers.setitem(v_newrow,"cust_id",v_cust_id)
ds_customers.setitem(v_newrow,"cust_name",v_cust_name)
ds_customers.setitem(v_newrow,"cust_street",v_cust_street)
ds_customers.setitem(v_newrow,"cust_city",v_cust_city)
ds_customers.setitem(v_newrow,"cust_state",upper(mid(trim(v_cust_state),1,2)))
ds_customers.setitem(v_newrow,"cust_salesof",v_cust_salesof)
ds_customers.setitem(v_newrow,"cust_channel",v_cust_channel)
ds_customers.setitem(v_newrow,"cust_salesdistr",v_cust_salesdistr)
ds_customers.setitem(v_newrow,"cust_Territory_ID",v_cust_Territory_ID)
ds_customers.setitem(v_newrow,"cust_salesrep_code",v_cust_salesrep_code)

if ds_customers.update() = -1 then
	rollback;
//	ds_customers.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true

end function

public function boolean of_new_salesrep (long v_row);long v_salesrep_code, v_newrow
string v_salesrep_name

v_salesrep_code = long(trim(dw_data.getitemstring(v_row,"sales_rep_code")))
v_salesrep_name = trim(dw_data.getitemstring(v_row,"sales_rep_name"))

v_newrow = ds_salesreps.insertrow(0)
ds_salesreps.setitem(v_newrow,"salesrep_code",v_salesrep_code)
ds_salesreps.setitem(v_newrow,"salesrep_name",v_salesrep_name)

if ds_salesreps.update() = -1 then
	rollback;
//	ds_salesreps.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_distcenter (long v_row);long v_newrow
string v_dc_name,  v_dc_code

v_dc_code = trim(dw_data.getitemstring(v_row,"dc_code"))
v_dc_name = trim(dw_data.getitemstring(v_row,"dc_name"))

v_newrow = ds_distcenters.insertrow(0)
ds_distcenters.setitem(v_newrow,"dc_code",v_dc_code)
ds_distcenters.setitem(v_newrow,"dc_name",v_dc_name)

if ds_distcenters.update() = -1 then
	rollback;
//	ds_distcenters.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	
	return false
End if

return true
end function

public function boolean of_new_territory (long v_row);long v_newrow
string v_territory_id,  v_territory_name

v_territory_id = trim(dw_data.getitemstring(v_row,"territory_code"))
v_territory_name = trim(dw_data.getitemstring(v_row,"territory"))

v_newrow = ds_territories.insertrow(0)
ds_territories.setitem(v_newrow,"territory_id",v_territory_id)
ds_territories.setitem(v_newrow,"territory_name",v_territory_name)

if ds_territories.update() = -1 then
	rollback;
//	ds_territories.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_zone (long v_row);long v_newrow
string v_zone_code,  v_zone_name

v_zone_code  = trim(dw_data.getitemstring(v_row,"zone_code"))
v_zone_name = trim(dw_data.getitemstring(v_row,"zone"))

v_newrow = ds_zones.insertrow(0)
ds_zones.setitem(v_newrow,"zone_code",v_zone_code)
ds_zones.setitem(v_newrow,"zone_name",v_zone_name)

if ds_zones.update() = -1 then
	rollback;
//	ds_zones.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_distchannel (long v_row);long v_newrow
string v_distch_code,  v_distch_name

v_distch_code = trim(dw_data.getitemstring(v_row,"dchannel_code"))
v_distch_name = trim(dw_data.getitemstring(v_row,"distribution_channel"))

v_newrow = ds_distchannels.insertrow(0)
ds_distchannels.setitem(v_newrow,"distch_code",v_distch_code)
ds_distchannels.setitem(v_newrow,"distch_name",v_distch_name)

if ds_distchannels.update() = -1 then
	rollback;
//	ds_distchannels.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_sector (long v_row);long v_newrow
string v_sector_code,  v_sector_name

v_sector_code = trim(dw_data.getitemstring(v_row,"division_code"))
v_sector_name = trim(dw_data.getitemstring(v_row,"division"))

v_newrow = ds_sectors.insertrow(0)
ds_sectors.setitem(v_newrow,"sector_code",v_sector_code)
ds_sectors.setitem(v_newrow,"sector_name",v_sector_name)

if ds_sectors.update() = -1 then
	rollback;
//	ds_sectors.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_material (long v_row);long v_newrow, v_find
string v_material_code,  v_material_name, v_category_code, v_subcategory_code, v_line_code, v_subline_code, v_brand_code, v_subbrand_code, v_sector_code

v_material_code = trim(dw_data.getitemstring(v_row,"item_code"))
v_material_name = trim(dw_data.getitemstring(v_row,"item_name"))
v_category_code = trim(dw_data.getitemstring(v_row,"category_code"))
v_subcategory_code = trim(dw_data.getitemstring(v_row,"subcategory_code"))
v_line_code = trim(dw_data.getitemstring(v_row,"line_code"))
v_subline_code = trim(dw_data.getitemstring(v_row,"subline_code"))
v_brand_code = trim(dw_data.getitemstring(v_row,"brand_code"))
v_subbrand_code = trim(dw_data.getitemstring(v_row,"sub_brand_code"))
v_sector_code = trim(dw_data.getitemstring(v_row,"division_code"))


v_newrow = ds_materials.insertrow(0)
ds_materials.setitem(v_newrow,"material_code",v_material_code)
ds_materials.setitem(v_newrow,"material_name",v_material_name)
ds_materials.setitem(v_newrow,"sector_code",v_sector_code)
// Check if Category exists
v_find = 0 
v_find = ds_categories.find( "category_code = '"+v_category_code+"'",1,ds_categories.rowcount())
if v_find = 0 then
	if not of_new_category(v_row) then
		rollback;
		return false
	End if
End if
ds_materials.setitem(v_newrow,"category_code",v_category_code)	

// Check if Sub Category exists
v_find = 0 
v_find = ds_subcategories.find( "subcategory_code = '"+v_subcategory_code+"'",1,ds_subcategories.rowcount())
if v_find = 0 then
	if not of_new_subcategory(v_row) then
		rollback;
		return false
	End if
End if
ds_materials.setitem(v_newrow,"subcategory_code",v_subcategory_code)	

// Check if Line exists
v_find = 0 
v_find = ds_lines.find( "line_code = '"+v_line_code+"'",1,ds_lines.rowcount())
if v_find = 0 then
	if not of_new_line(v_row) then
		rollback;
		return false
	End if
End if
ds_materials.setitem(v_newrow,"line_code",v_line_code)	

// Check if Sub Line exists
v_find = 0 
v_find = ds_sublines.find( "subline_code = '"+v_subline_code+"'",1,ds_sublines.rowcount())
if v_find = 0 then
	if not of_new_subline(v_row) then
		rollback;
		return false
	End if
End if
ds_materials.setitem(v_newrow,"subline_code",v_subline_code)	

// Check if Brand exists
v_find = 0 
v_find = ds_brands.find( "brand_code = '"+v_brand_code+"'",1,ds_brands.rowcount())
if v_find = 0 then
	if not of_new_brand(v_row) then
		rollback;
		return false
	End if
End if
ds_materials.setitem(v_newrow,"brand_code",v_brand_code)	

// Check if SubBrand exists
//if v_subbrand_code = "16801" then
//	msg("subbrand",1)
//End if

v_find = 0 
v_find = ds_subbrands.find( "subbrand_code = '"+v_subbrand_code+"'",1,ds_subbrands.rowcount())
if v_find = 0 then
	if not of_new_subbrand(v_row) then
		rollback;
		return false
	End if
End if
ds_materials.setitem(v_newrow,"subbrand_code",v_subbrand_code)	


	
if ds_materials.update() = -1 then
	rollback;
//	ds_materials.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_category (long v_row);long v_newrow
string v_category_code,  v_category_name

v_category_code  = trim(dw_data.getitemstring(v_row,"category_code"))
v_category_name = trim(dw_data.getitemstring(v_row,"category"))

v_newrow = ds_categories.insertrow(0)
ds_categories.setitem(v_newrow,"category_code",v_category_code)
ds_categories.setitem(v_newrow,"category_name",v_category_name)

if ds_categories.update() = -1 then
	rollback;
//	ds_categories.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_subcategory (long v_row);long v_newrow
string v_subcategory_code,  v_subcategory_name

v_subcategory_code  = trim(dw_data.getitemstring(v_row,"subcategory_code"))
v_subcategory_name = trim(dw_data.getitemstring(v_row,"subcategory"))

v_newrow = ds_subcategories.insertrow(0)
ds_subcategories.setitem(v_newrow,"subcategory_code",v_subcategory_code)
ds_subcategories.setitem(v_newrow,"subcategory_name",v_subcategory_name)

if ds_subcategories.update() = -1 then
	rollback;
//	ds_subcategories.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_line (long v_row);long v_newrow
string v_line_code,  v_line_name

v_line_code  = trim(dw_data.getitemstring(v_row,"line_code"))
v_line_name = trim(dw_data.getitemstring(v_row,"product_line"))

v_newrow = ds_lines.insertrow(0)
ds_lines.setitem(v_newrow,"line_code",v_line_code)
ds_lines.setitem(v_newrow,"line_name",v_line_name)

if ds_lines.update() = -1 then
	rollback;
//	ds_lines.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_subline (long v_row);long v_newrow
string v_subline_code,  v_subline_name

v_subline_code  = trim(dw_data.getitemstring(v_row,"subline_code"))
v_subline_name = trim(dw_data.getitemstring(v_row,"product_subline"))

v_newrow = ds_sublines.insertrow(0)
ds_sublines.setitem(v_newrow,"subline_code",v_subline_code)
ds_sublines.setitem(v_newrow,"subline_name",v_subline_name)

if ds_sublines.update() = -1 then
	rollback;
//	ds_sublines.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_brand (long v_row);long v_newrow
string v_brand_code,  v_brand_name

v_brand_code  = trim(dw_data.getitemstring(v_row,"brand_code"))
v_brand_name = trim(dw_data.getitemstring(v_row,"brand"))

v_newrow = ds_brands.insertrow(0)
ds_brands.setitem(v_newrow,"brand_code",v_brand_code)
ds_brands.setitem(v_newrow,"brand_name",v_brand_name)

if ds_brands.update() = -1 then
	rollback;
//	ds_brands.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)	
	halt close
	return false
End if

return true
end function

public function boolean of_new_subbrand (long v_row);long v_newrow
string v_subbrand_code,  v_subbrand_name

v_subbrand_code  =trim(dw_data.getitemstring(v_row,"sub_brand_code"))
v_subbrand_name = trim(dw_data.getitemstring(v_row,"sub_brand"))

v_newrow = ds_subbrands.insertrow(0)
ds_subbrands.setitem(v_newrow,"subbrand_code",v_subbrand_code)
ds_subbrands.setitem(v_newrow,"subbrand_name",v_subbrand_name)

if ds_subbrands.update() = -1 then
	rollback;
//	ds_subbrands.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_company (long v_row);long v_newrow
string v_company_id,  v_company_name

v_company_id  = trim(dw_data.getitemstring(v_row,"manufacturing_company_code"))
v_company_name = trim(dw_data.getitemstring(v_row,"manufacturing_company"))
v_company_name = Replace (v_company_name, POS(v_company_name, "'"), 1, "'")

v_newrow = ds_companies.insertrow(0)
ds_companies.setitem(v_newrow,"company_id",v_company_id)
ds_companies.setitem(v_newrow,"company_name",v_company_name)

if ds_companies.update() = -1 then
	rollback;
//	ds_companies.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public subroutine of_get_dates_last_3_months ();int v_year_act, v_month_act, v_year_ant, v_month_ant, i, v_year_3mago, v_month_3mago


v_year_act = vi_year
v_month_act = vi_month

/// Get Last month
v_month_ant = v_month_act - 1
if v_month_ant = 0 then
	v_month_ant = 12
	v_year_ant = v_year_act - 1
Else
	v_year_ant = v_year_act
End if
// Get Month 3 Months Ago
v_month_3mago = v_month_ant
v_year_3mago = v_year_ant
for i = 1 to 3
	v_month_3mago -= 1
	if v_month_3mago = 0 then
		v_month_3mago = 12
		v_year_3mago -= 1
	End if
Next

vi_f1_last_3_months = datetime(date(v_year_3mago,v_month_3mago,1),time(0,0,0))
vi_f2_last_3_months = gf_last_day2(v_year_ant,v_month_ant)
end subroutine

public function boolean of_update_customers ();long i, v_find
double v_sales
string v_cust_id

ds_customers.retrieve()

of_get_dates_last_3_months()

ds_sales_3months.retrieve(vi_f1_last_3_months, vi_f2_last_3_months)

for i = 1 to ds_sales_3months.rowcount()
	v_sales = ds_sales_3months.getitemnumber(i,"sales")
	v_cust_id = ds_sales_3months.getitemstring(i,"customer_code")
	
	v_find = ds_customers.find("cust_id = '"+v_cust_id+"'",1,ds_customers.rowcount())
	if v_find > 0 then
		ds_customers.setitem(v_find,"sales_last_3months",v_sales)
	End if
Next

if ds_customers.update() = -1 then
	rollback;
//	ds_customers.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true

end function

public function boolean of_new_company_m (string v_company_id, string v_company_name);long v_newrow

v_company_name = Replace (v_company_name, POS(v_company_name, "'"), 1, "'")

v_newrow = ds_companies.insertrow(0)
ds_companies.setitem(v_newrow,"company_id",v_company_id)
ds_companies.setitem(v_newrow,"company_name",v_company_name)


if ds_companies.update() = -1 then
	rollback;
//	ds_companies.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_category_m (string v_category_code, string v_category_name);long v_newrow

v_newrow = ds_categories.insertrow(0)
ds_categories.setitem(v_newrow,"category_code",v_category_code)
ds_categories.setitem(v_newrow,"category_name",v_category_name)

if ds_categories.update() = -1 then
	rollback;
//	ds_categories.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_subcategory_m (string v_subcategory_code, string v_subcategory_name);long v_newrow

v_newrow = ds_subcategories.insertrow(0)
ds_subcategories.setitem(v_newrow,"subcategory_code",v_subcategory_code)
ds_subcategories.setitem(v_newrow,"subcategory_name",v_subcategory_name)

if ds_subcategories.update() = -1 then
	rollback;
//	ds_subcategories.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_line_m (string v_line_code, string v_line_name);long v_newrow

v_newrow = ds_lines.insertrow(0)
ds_lines.setitem(v_newrow,"line_code",v_line_code)
ds_lines.setitem(v_newrow,"line_name",v_line_name)

if ds_lines.update() = -1 then
	rollback;
//	ds_lines.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_subline_m (string v_subline_code, string v_subline_name);long v_newrow

v_newrow = ds_sublines.insertrow(0)
ds_sublines.setitem(v_newrow,"subline_code",v_subline_code)
ds_sublines.setitem(v_newrow,"subline_name",v_subline_name)

if ds_sublines.update() = -1 then
	rollback;
//	ds_sublines.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_new_brand_m (string v_brand_code, string v_brand_name);long v_newrow

v_newrow = ds_brands.insertrow(0)
ds_brands.setitem(v_newrow,"brand_code",v_brand_code)
ds_brands.setitem(v_newrow,"brand_name",v_brand_name)

if ds_brands.update() = -1 then
	rollback;
//	ds_brands.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)	
	halt close
	return false
End if

return true
end function

public function boolean of_new_subbrand_m (string v_subbrand_code, string v_subbrand_name);long v_newrow

v_newrow = ds_subbrands.insertrow(0)
ds_subbrands.setitem(v_newrow,"subbrand_code",v_subbrand_code)
ds_subbrands.setitem(v_newrow,"subbrand_name",v_subbrand_name)

if ds_subbrands.update() = -1 then
	rollback;
//	ds_subbrands.of_errmsg()
	gf_log_insert("Import Sales","Error: "+string(vg_num_error)+" - "+vg_name_error)
	halt close
	return false
End if

return true
end function

public function boolean of_materials_refresh ();int v_imp, i, v_find, v_find2
string v_path ="C:\sftp\CPower_Materials.csv"
string v_material_code, v_material_name, v_company_id, v_company_name, v_sector_code, v_sector_name, &
v_category_code, v_category_name, v_subcategory_code, v_subcategory_name, v_line_code, v_line_name, &
v_subline_code, v_subline_name, v_brand_code, v_brand_name, v_subbrand_code, v_subbrand_name, v_ean
long v_st_x_cas

ds_sectors.retrieve()
ds_materials.retrieve()
ds_categories.retrieve()
ds_subcategories.retrieve()
ds_lines.retrieve()
ds_sublines.retrieve()
ds_brands.retrieve()
ds_subbrands.retrieve()
ds_companies.retrieve()

v_imp = dw_materials.importfile(CSV!,v_path,2)

if v_imp <= 0 then return true

for i = 1 to dw_materials.rowcount()
	v_material_code = dw_materials.getitemstring(i,"material_code")
	v_material_name = dw_materials.getitemstring(i,"material_name")
	v_company_id = dw_materials.getitemstring(i,"company_id")
	v_company_name = dw_materials.getitemstring(i,"company_name")
	v_sector_code = dw_materials.getitemstring(i,"sector_code")
	v_sector_name = dw_materials.getitemstring(i,"sector_name")
	v_category_code = dw_materials.getitemstring(i,"category_code")
	v_category_name = dw_materials.getitemstring(i,"category_name")
	v_subcategory_code = dw_materials.getitemstring(i,"subcategory_code")
	v_subcategory_name = dw_materials.getitemstring(i,"subcategory_name")
	v_line_code = dw_materials.getitemstring(i,"line_code")
	v_line_name = dw_materials.getitemstring(i,"line_name")
	v_subline_code = dw_materials.getitemstring(i,"subline_code")
	v_subline_name = dw_materials.getitemstring(i,"subline_name")	
	v_brand_code = dw_materials.getitemstring(i,"brand_code")
	v_brand_name = dw_materials.getitemstring(i,"brand_name")
	v_subbrand_code = dw_materials.getitemstring(i,"subbrand_code")
	v_subbrand_name = dw_materials.getitemstring(i,"subbrand_name")	
	v_st_x_cas= dw_materials.getitemnumber(i,"st_x_cas")
	v_ean = dw_materials.getitemstring(i,"ean")
	
    v_find = ds_materials.find("material_code = '"+v_material_code+"'",1,ds_materials.rowcount())
	if v_find > 0 then
		ds_materials.setitem(v_find,"material_name",v_material_name)
		// Companies & Sectors
		v_find2 = 0
		v_find2 = ds_companies.find("company_id ='"+v_company_id+"'",1,ds_companies.rowcount())
		if v_find2 = 0 then
			of_new_company_m(v_company_id,v_company_name)
		Else
			ds_companies.setitem(v_find2,"company_name",v_company_name)
		End if
		ds_materials.setitem(v_find,"company_id",v_company_id)
		ds_materials.setitem(v_find,"sector_code",v_sector_code)
		/// Categories
		v_find2 = 0
		v_find2 = ds_categories.find("category_code ='"+v_category_code+"'",1,ds_categories.rowcount())	
		if v_find2 = 0 then		
			of_new_category_m(v_category_code,v_category_name)
		Else
			ds_categories.setitem(v_find2,"category_name",v_category_name)
		End if
		ds_materials.setitem(v_find,"category_code",v_category_code)
		/// Sub Categories
		v_find2 = 0
		v_find2 = ds_subcategories.find("subcategory_code ='"+v_subcategory_code+"'",1,ds_subcategories.rowcount())	
		if v_find2 = 0 then		
			of_new_subcategory_m(v_subcategory_code,v_subcategory_name)
		Else
			ds_subcategories.setitem(v_find2,"subcategory_name",v_subcategory_name)
		End if
		ds_materials.setitem(v_find,"subcategory_code",v_subcategory_code)
		/// Lines
		v_find2 = 0
		v_find2 = ds_lines.find("line_code ='"+v_line_code+"'",1,ds_lines.rowcount())	
		if v_find2 = 0 then		
			of_new_line_m(v_line_code,v_line_name)
		Else
			ds_lines.setitem(v_find2,"line_name",v_line_name)
		End if
		ds_materials.setitem(v_find,"line_code",v_line_code)		
		/// Sub Lines
		v_find2 = 0
		v_find2 = ds_sublines.find("subline_code ='"+v_subline_code+"'",1,ds_sublines.rowcount())	
		if v_find2 = 0 then		
			of_new_subline_m(v_subline_code,v_subline_name)
		Else
			ds_sublines.setitem(v_find2,"subline_name",v_subline_name)
		End if
		ds_materials.setitem(v_find,"subline_code",v_subline_code)	
		/// Brand
		v_find2 = 0
		v_find2 = ds_brands.find("brand_code ='"+v_brand_code+"'",1,ds_brands.rowcount())	
		if v_find2 = 0 then		
			of_new_brand_m(v_brand_code,v_brand_name)
		Else
			ds_brands.setitem(v_find2,"brand_name",v_brand_name)
		End if
		ds_materials.setitem(v_find,"brand_code",v_brand_code)		
		/// Sub Brand
		v_find2 = 0
		v_find2 = ds_subbrands.find("subbrand_code ='"+v_subbrand_code+"'",1,ds_subbrands.rowcount())	
		if v_find2 = 0 then		
			of_new_subbrand_m(v_subbrand_code,v_subbrand_name)
		Else
			ds_subbrands.setitem(v_find2,"subbrand_name",v_subbrand_name)
		End if
		ds_materials.setitem(v_find,"subbrand_code",v_subbrand_code)		
		
		// EAN & STXCAS
		if gf_isnull(ds_materials.getitemstring(v_find,"upc_st")) then
			ds_materials.setitem(v_find,"upc_st",v_ean)	
		End if
		
//		ds_materials.setitem(v_find,"st_x_cas",v_st_x_cas)	
	End if
Next


if ds_materials.update() = -1 then
	rollback;
	gf_log_insert("Refresh Materials","Error: "+string(vg_num_error)+" - "+vg_name_error)
End if

if ds_categories.update() = -1 then
	rollback;
	gf_log_insert("Refresh Categories","Error: "+string(vg_num_error)+" - "+vg_name_error)
End if

if ds_subcategories.update() = -1 then
	rollback;
	gf_log_insert("Refresh Sub Categories","Error: "+string(vg_num_error)+" - "+vg_name_error)
End if
	
if ds_lines.update() = -1 then
	rollback;
	gf_log_insert("Refresh Lines","Error: "+string(vg_num_error)+" - "+vg_name_error)
End if

if ds_sublines.update() = -1 then
	rollback;
	gf_log_insert("Refresh SubLines","Error: "+string(vg_num_error)+" - "+vg_name_error)
End if

if ds_brands.update() = -1 then
	rollback;
	gf_log_insert("Refresh Brands","Error: "+string(vg_num_error)+" - "+vg_name_error)
End if	

if ds_subbrands.update() = -1 then
	rollback;
	gf_log_insert("Refresh Sub Brands","Error: "+string(vg_num_error)+" - "+vg_name_error)
End if

if ds_companies.update() = -1 then
	rollback;
	gf_log_insert("Refresh Companies","Error: "+string(vg_num_error)+" - "+vg_name_error)
End if


return true

end function

on w_import_sales_background.create
int iCurrent
call super::create
this.hpb_1=create hpb_1
this.st_1=create st_1
this.sle_stat=create sle_stat
this.dw_1=create dw_1
this.ddlb_month=create ddlb_month
this.st_2=create st_2
this.st_3=create st_3
this.st_4=create st_4
this.ddlb_year=create ddlb_year
this.dw_materials=create dw_materials
this.gb_1=create gb_1
this.ds_max_sales=create ds_max_sales
this.ds_sales_3months=create ds_sales_3months
this.ds_companies=create ds_companies
this.ds_sales=create ds_sales
this.ds_subbrands=create ds_subbrands
this.ds_brands=create ds_brands
this.ds_sublines=create ds_sublines
this.ds_lines=create ds_lines
this.ds_subcategories=create ds_subcategories
this.ds_categories=create ds_categories
this.ds_materials=create ds_materials
this.ds_sectors=create ds_sectors
this.ds_distchannels=create ds_distchannels
this.ds_zones=create ds_zones
this.ds_territories=create ds_territories
this.ds_distcenters=create ds_distcenters
this.ds_salesreps=create ds_salesreps
this.ds_customers=create ds_customers
iCurrent=UpperBound(this.Control)
this.Control[iCurrent+1]=this.hpb_1
this.Control[iCurrent+2]=this.st_1
this.Control[iCurrent+3]=this.sle_stat
this.Control[iCurrent+4]=this.dw_1
this.Control[iCurrent+5]=this.ddlb_month
this.Control[iCurrent+6]=this.st_2
this.Control[iCurrent+7]=this.st_3
this.Control[iCurrent+8]=this.st_4
this.Control[iCurrent+9]=this.ddlb_year
this.Control[iCurrent+10]=this.dw_materials
this.Control[iCurrent+11]=this.gb_1
end on

on w_import_sales_background.destroy
call super::destroy
destroy(this.hpb_1)
destroy(this.st_1)
destroy(this.sle_stat)
destroy(this.dw_1)
destroy(this.ddlb_month)
destroy(this.st_2)
destroy(this.st_3)
destroy(this.st_4)
destroy(this.ddlb_year)
destroy(this.dw_materials)
destroy(this.gb_1)
destroy(this.ds_max_sales)
destroy(this.ds_sales_3months)
destroy(this.ds_companies)
destroy(this.ds_sales)
destroy(this.ds_subbrands)
destroy(this.ds_brands)
destroy(this.ds_sublines)
destroy(this.ds_lines)
destroy(this.ds_subcategories)
destroy(this.ds_categories)
destroy(this.ds_materials)
destroy(this.ds_sectors)
destroy(this.ds_distchannels)
destroy(this.ds_zones)
destroy(this.ds_territories)
destroy(this.ds_distcenters)
destroy(this.ds_salesreps)
destroy(this.ds_customers)
end on

event open;call super::open;//this.SetToolbar(1, False, AlignAtLeft!,'CUSA App')
this.SetToolbar(1, False )

vi_stringparm = message.stringparm

dw_data.of_enabled( false)
//
//ddlb_year.selectitem(  year(today()) - 2014 )
//ddlb_month.selectitem( month(today()) )



timer(10)



end event

event close;call super::close;this.SetToolbar(1, TRUE, AlignAtLeft!,'CUSA App')

end event

event timer;call super::timer;Timer(0)

dw_data.reset()
int v_imp

string v_path

choose case vi_stringparm
	case "current_month"
		v_path = "C:\sftp\Sales_Database_Fixed.csv"
	case "last_month"
		v_path = "C:\sftp\Sales_Database_Last_Month_Fixed.csv"
End choose

///// Temporal sobre demanda
//v_path = "C:\AIWorkspace\CPower Export OnDemand.csv"


v_imp = dw_data.importfile(CSV!,v_path,2)


of_sync()
halt close
close(this)
end event

type dw_data from w_plantilla`dw_data within w_import_sales_background
integer x = 5
integer y = 548
integer width = 4530
integer height = 1244
integer taborder = 60
string dataobject = "dw_sales_external"
boolean hscrollbar = true
boolean vscrollbar = true
boolean vi_setsqlca = true
end type

type hpb_1 from hprogressbar within w_import_sales_background
integer x = 306
integer y = 424
integer width = 1472
integer height = 68
boolean bringtotop = true
unsignedinteger maxposition = 100
integer setstep = 1
boolean smoothscroll = true
end type

type st_1 from statictext within w_import_sales_background
integer x = 55
integer y = 308
integer width = 247
integer height = 64
boolean bringtotop = true
integer textsize = -10
integer weight = 400
fontcharset fontcharset = ansi!
fontpitch fontpitch = variable!
fontfamily fontfamily = swiss!
string facename = "Tahoma"
long textcolor = 33554432
long backcolor = 67108864
string text = "Status:"
boolean focusrectangle = false
end type

type sle_stat from singlelineedit within w_import_sales_background
integer x = 306
integer y = 288
integer width = 1472
integer height = 104
integer taborder = 50
boolean bringtotop = true
integer textsize = -10
integer weight = 400
fontcharset fontcharset = ansi!
fontpitch fontpitch = variable!
fontfamily fontfamily = swiss!
string facename = "Tahoma"
long textcolor = 8388608
borderstyle borderstyle = stylelowered!
end type

type dw_1 from u_datawindow within w_import_sales_background
boolean visible = false
integer x = 2363
integer y = 1872
integer width = 1481
integer height = 264
integer taborder = 80
boolean hscrollbar = true
boolean vscrollbar = true
end type

type ddlb_month from dropdownlistbox within w_import_sales_background
integer x = 955
integer y = 72
integer width = 773
integer height = 744
integer taborder = 20
boolean bringtotop = true
integer textsize = -10
integer weight = 400
fontcharset fontcharset = ansi!
fontpitch fontpitch = variable!
fontfamily fontfamily = swiss!
string facename = "Tahoma"
long textcolor = 33554432
boolean sorted = false
boolean vscrollbar = true
string item[] = {"01 - January","02 - February","03 - March","04 - April","05 - May","06 - June","07 - July","08 - August","09 - September","10 - October","11 - November","12 - December"}
borderstyle borderstyle = stylelowered!
end type

type st_2 from statictext within w_import_sales_background
integer x = 91
integer y = 88
integer width = 169
integer height = 64
boolean bringtotop = true
integer textsize = -10
integer weight = 400
fontcharset fontcharset = ansi!
fontpitch fontpitch = variable!
fontfamily fontfamily = swiss!
string facename = "Tahoma"
long textcolor = 33554432
long backcolor = 67108864
string text = "Year:"
boolean focusrectangle = false
end type

type st_3 from statictext within w_import_sales_background
integer x = 727
integer y = 88
integer width = 197
integer height = 64
boolean bringtotop = true
integer textsize = -10
integer weight = 400
fontcharset fontcharset = ansi!
fontpitch fontpitch = variable!
fontfamily fontfamily = swiss!
string facename = "Tahoma"
long textcolor = 33554432
long backcolor = 67108864
string text = "Month:"
boolean focusrectangle = false
end type

type st_4 from statictext within w_import_sales_background
integer x = 37
integer y = 416
integer width = 265
integer height = 64
boolean bringtotop = true
integer textsize = -10
integer weight = 400
fontcharset fontcharset = ansi!
fontpitch fontpitch = variable!
fontfamily fontfamily = swiss!
string facename = "Tahoma"
long textcolor = 33554432
long backcolor = 67108864
string text = "Progress:"
boolean focusrectangle = false
end type

type ddlb_year from dropdownlistbox within w_import_sales_background
integer x = 247
integer y = 72
integer width = 375
integer height = 760
integer taborder = 50
boolean bringtotop = true
integer textsize = -10
integer weight = 400
fontcharset fontcharset = ansi!
fontpitch fontpitch = variable!
fontfamily fontfamily = swiss!
string facename = "Tahoma"
long textcolor = 33554432
boolean vscrollbar = true
string item[] = {"2015","2016","2017","2018","2019","2020","2021","2022","2023","2024","2025","2026","2027","2028","2029","2030"}
borderstyle borderstyle = stylelowered!
end type

type dw_materials from u_datawindow within w_import_sales_background
integer x = 23
integer y = 1864
integer width = 2030
integer height = 1272
integer taborder = 90
boolean bringtotop = true
string dataobject = "dw_materials_refresh_external"
end type

type gb_1 from groupbox within w_import_sales_background
integer x = 37
integer y = 8
integer width = 1755
integer height = 212
integer taborder = 30
integer textsize = -10
integer weight = 400
fontcharset fontcharset = ansi!
fontpitch fontpitch = variable!
fontfamily fontfamily = swiss!
string facename = "Tahoma"
long textcolor = 33554432
long backcolor = 67108864
end type

type ds_max_sales from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_max_sales"
boolean vi_setsqlca = true
end type

on ds_max_sales.create
call super::create
end on

on ds_max_sales.destroy
call super::destroy
end on

type ds_sales_3months from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_sales_by_customer_last_3months"
boolean vi_setsqlca = true
end type

on ds_sales_3months.create
call super::create
end on

on ds_sales_3months.destroy
call super::destroy
end on

type ds_companies from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_companies"
boolean vi_setsqlca = true
end type

on ds_companies.create
call super::create
end on

on ds_companies.destroy
call super::destroy
end on

type ds_sales from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_sales"
boolean vi_setsqlca = true
end type

on ds_sales.create
call super::create
end on

on ds_sales.destroy
call super::destroy
end on

type ds_subbrands from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_subbrands"
boolean vi_setsqlca = true
end type

on ds_subbrands.create
call super::create
end on

on ds_subbrands.destroy
call super::destroy
end on

type ds_brands from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_brands"
boolean vi_setsqlca = true
end type

on ds_brands.create
call super::create
end on

on ds_brands.destroy
call super::destroy
end on

type ds_sublines from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_sublines"
boolean vi_setsqlca = true
end type

on ds_sublines.create
call super::create
end on

on ds_sublines.destroy
call super::destroy
end on

type ds_lines from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_lines"
boolean vi_setsqlca = true
end type

on ds_lines.create
call super::create
end on

on ds_lines.destroy
call super::destroy
end on

type ds_subcategories from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_subcategories"
boolean vi_setsqlca = true
end type

on ds_subcategories.create
call super::create
end on

on ds_subcategories.destroy
call super::destroy
end on

type ds_categories from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_categories"
boolean vi_setsqlca = true
end type

on ds_categories.create
call super::create
end on

on ds_categories.destroy
call super::destroy
end on

type ds_materials from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_materials"
boolean vi_setsqlca = true
end type

on ds_materials.create
call super::create
end on

on ds_materials.destroy
call super::destroy
end on

type ds_sectors from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_sectors"
boolean vi_setsqlca = true
end type

on ds_sectors.create
call super::create
end on

on ds_sectors.destroy
call super::destroy
end on

type ds_distchannels from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_distchannels"
boolean vi_setsqlca = true
end type

on ds_distchannels.create
call super::create
end on

on ds_distchannels.destroy
call super::destroy
end on

type ds_zones from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_zones"
boolean vi_setsqlca = true
end type

on ds_zones.create
call super::create
end on

on ds_zones.destroy
call super::destroy
end on

type ds_territories from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_territories"
boolean vi_setsqlca = true
end type

on ds_territories.create
call super::create
end on

on ds_territories.destroy
call super::destroy
end on

type ds_distcenters from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_distcenters"
boolean vi_setsqlca = true
end type

on ds_distcenters.create
call super::create
end on

on ds_distcenters.destroy
call super::destroy
end on

type ds_salesreps from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_salesreps"
boolean vi_setsqlca = true
end type

on ds_salesreps.create
call super::create
end on

on ds_salesreps.destroy
call super::destroy
end on

type ds_customers from u_datastore within w_import_sales_background descriptor "pb_nvo" = "true" 
string dataobject = "dw_customers"
boolean vi_setsqlca = true
end type

on ds_customers.create
call super::create
end on

on ds_customers.destroy
call super::destroy
end on

