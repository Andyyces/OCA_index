# MAV1 (zavisla promenna)
def vypocet_mav(series):
    return np.abs(series).mean()
# vypocet
mav_results = RER.apply(vypocet_mav)


# PCG (nezavisla promenna)
def vypcoet_pcg(reference_country, comparison_country):
    ref_data = gdp_percap[reference_country].astype(float)
    comp_data = gdp_percap[comparison_country].astype(float)
    
    # log difference
    ref_log_diff = np.log(ref_data) - np.log(ref_data.shift(1))
    comp_log_diff = np.log(comp_data) - np.log(comp_data.shift(1))
    
    # absolutni diference
    abs_diff = np.abs(ref_log_diff - comp_log_diff)
    
    # smazani NA hodnoty
    abs_diff = abs_diff.dropna()
    
    # vypocet PCG
    pcg = abs_diff.mean()
    
    return pcg

# Vypocet PCG vzhledem k euroarea
reference_country = 'Euro area'
pcg_values = {}

for country in gdp_percap.columns:
    if country != reference_country:
        pcg = vypocet_pcg(reference_country, country)
        pcg_values[country] = pcg
# serazeni
sorted_pcg = sorted(pcg_values.items(), key=lambda x: x[1])


# STR (nezavisla promenna)
def calculate_str(country, reference='Euro area'):
    str_sum = 0
    years = STR_agri.index  
    T = len(years)
    
    for year in years:
        for dataset in [STR_agri, STR_industry, STR_services]:
            country_value = safe_float(dataset.loc[year, country])
            reference_value = safe_float(dataset.loc[year, reference])
            if not np.isnan(country_value) and not np.isnan(reference_value):
                str_sum += abs(country_value - reference_value)
    return str_sum / T if T > 0 else np.nan

# ziskani listu zemi (bez 'Euro area')
countries = [col for col in STR_agri.columns if col != 'Euro area']

# vypocet
resultsdix = {country: calculate_str(country) for country in countries}

# transformace do dataframe
str_results = pd.DataFrame.from_dict(resultsdix, orient='index', columns=['STR'])


# TRADE (nezavisla promenna)
def vypocet_trade(gdp_df, export_fromEURZ, export_toEURZ, euro_area_col='Euro area'):
   
    # Filtr: vsechny zeme krome Euro area
    countries = [col for col in gdp_df.columns if col != euro_area_col]
    
    # vytvoreni uloziste pro hodnoty TRADE
    trade_values = {}
    
    # Filtr: Euro area HDP
    euro_area_gdp = gdp_df_adjusted[euro_area_col]
    
    for country in countries:
        country_gdp = gdp_df_adjusted[country]
        
        # Vypocet exp a imp, deleno HDP
        avg_ratio_to_EURZ = (export_toEURZ[country] / country_gdp)
        avg_ratio_from_EURZ = (import_fromEURZ[country] / euro_area_gdp)
        
        # Vypocet TRADE
        trade_values[country] = (avg_ratio_to_EURZ + avg_ratio_from_EURZ).mean()
    
    return pd.Series(trade_values)

    # Aplikace funkce a ziskani hodnot TRADE
trade_result = vypocet_trade(country_gdp, import_fromEURZ, export_toEURZ)


explanatory_data2 = pd.DataFrame(resultsdix.items(), columns=['Country', 'DIX'])
explanatory_data2.set_index('Country', inplace=True)
explanatory_data2['TRADE'] = trade_result2
explanatory_data2['PCG'] = pcg_values
explanatory_data2['MAV'] = mav_results
explanatory_data2 = explanatory_data2.drop('Sweden', axis=0)
explanatory_data2 = explanatory_data2.drop('Switzerland', axis=0)
explanatory_data2 = explanatory_data2.drop('United Kingdom', axis=0)
explanatory_data2 = explanatory_data2.drop('Malta', axis=0)
explanatory_data2 = explanatory_data2.drop('Luxembourg', axis=0)
explanatory_data2 = explanatory_data2.drop('Ireland', axis=0)
explanatory_data2 = explanatory_data2.drop('Cyprus', axis=0)

model2 = ols('MAV ~ PCG + DIX + TRADE', data = explanatory_data2).fit(cov_type='HC3')
print(model2.summary())

# Heteroskedasticita - Breusch-Pagan test
bp_test = het_breuschpagan(model2.resid, model.model.exog)
print("\nBreusch-Pagan test heteroskedasticity:")
labels = ['LM statistic', 'LM-test p-value', 'F-statistic', 'F-test p-value']
print(dict(zip(labels, bp_test)))

# Normalita rezidui - Shapiro-Wilk test
_, p_value = stats.shapiro(model2.resid)
print("\nShapiro-Wilk test normality:")
print(f"p-value: {p_value}")
