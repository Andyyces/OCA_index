import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from statsmodels.compat import lzip
import statsmodels.api as sm
from statsmodels.stats.diagnostic import het_breuschpagan
from scipy import stats
from statsmodels.formula.api import ols
from statsmodels.formula.api import rlm

# Y (zavisla promenna) dennni data
def exchange_rate_volatilities(df):
    # Vypocet zmeny v logaritmu pro vsechny zeme
    log_data = np.log(df)

    # Vypocet smerodatne odchylky, indexovano podle roku
    annual_means = log_data.groupby(log_data.index.year).mean()
    annual_diffs = annual_means.diff()
    country_volatilities = annual_diffs.std()

    return country_volatilities

country_volatilities = exchange_rate_volatilities(y)


# SYMMETRY
def vypocet_symmetry(country_series, euro_series):
    # Pro jistotu prevadim na numeric
    country_numeric = pd.to_numeric(country_series, errors='coerce')
    euro_numeric = pd.to_numeric(euro_series, errors='coerce')

    # Smazat NaN
    valid_data = ~(country_numeric.isna() | euro_numeric.isna())
    country_clean = country_numeric[valid_data]
    euro_clean = euro_numeric[valid_data]

   # Vypocet podilu GDP(t) / GDP(t-1)
    country_ratio = country_clean / country_clean.shift(1)
    euro_ratio = euro_clean / euro_clean.shift(1)
    # Smazani prvni NAN hodnoty, ktera vznikne po vypoctu
    country_ratio = country_ratio.dropna()
    euro_ratio = euro_ratio.dropna()

    # log
    country_log = np.log(country_ratio)
    euro_log = np.log(euro_ratio)

    # Rozdil log
    log_diff = np.abs(country_log - euro_log)

    # Std dev
    return np.std(log_diff)

# Vypocet symetricnosti, aplikace vytvorene funkce na dataset
symmetry = {}
for country in gdp_transposed.columns[1:]:  # Preskocit 'Euro area'
    symmetry[country] = vypocet_symmetry(gdp_transposed[country], gdp_transposed['Euro area'])

# SIZE
def vypocet_size(country_series, euro_series):
    # Pro jistotu prevadim na numeric
    country_numeric = pd.to_numeric(country_series, errors='coerce')
    euro_numeric = pd.to_numeric(euro_series, errors='coerce')
    
    # Smazat NaN
    valid_data = ~(country_numeric.isna() | euro_numeric.isna())
    country_clean = country_numeric[valid_data]
    euro_clean = euro_numeric[valid_data]
    
    # Mam dostatek dat?
    if len(country_clean) == 0:
        return np.nan
    
    # Vypocet
    country_log = np.log(country_clean)
    euro_log = np.log(euro_clean)
    size = (country_log + euro_log).mean()/2
    return size

# Vypocet SIZE, aplikace vytvorene funkce na dataset
size = {}
for country in gdp_transposed.columns[1:]:  # Preskocit 'Euro area'
    size[country] = vypocet_size(gdp_transposed[country], gdp_transposed['Euro area'])

# OPEN
def vypocet_open(exports, imports, gdp):
    return (exports + imports) / gdp

# Transponovani vsech datatsetu
Export_all_transposed = Export_all.transpose()
Import_all_transposed = Import_all.transpose()
gdp_transposed = gdp.transpose()

# Stejne indexovani roku
years = Export_all_transposed.index.intersection(Import_all_transposed.index).intersection(gdp_transposed.index)

# Vytvoreni dataframe na ulozeni vysledku
results = pd.DataFrame(index=years, columns=Export_all_transposed.columns)

# Vypocet OPEN vsechny zeme vsechny roky
for year in years:
    for country in Export_all_transposed.columns:
        exports = Export_all_transposed.loc[year, country]
        imports = Import_all_transposed.loc[year, country]
        gdp_value = gdp_transposed.loc[year, country]
        
        # NA hodnoty?
        if pd.notna(exports) and pd.notna(imports) and pd.notna(gdp_value) and gdp_value != 0:
            open_value = vypocet_open(exports, imports, gdp_value)
            results.loc[year, country] = open_value
        else:
            results.loc[year, country] = np.nan

# Prumer za vsechny roky, deleni dvema protoze bilateralni data
mean_open = results.mean() /2


# TRADE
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


# DISSIM SITC
def vypocet_dissim(SITCA, SITCB, SITCC, EXP):
    
    SITCA_SHARE = SITCA.div(EXP)  # podil kategorie A na celkovem exportu
    SITCB_SHARE = SITCB.div(EXP)  # podil kategorie B na celkovem exportu
    SITCC_SHARE = SITCC.div(EXP)  # podil kategorie C na celkovem exportu
    
    # vypocet eurozony
    EURO_SITCA_SHARE = SITCA_SHARE['Euro area']
    EURO_SITCB_SHARE = SITCB_SHARE['Euro area']
    EURO_SITCC_SHARE = SITCC_SHARE['Euro area']
    
    # pro ulozeni vysledku
    dissim_sums = {country: 0 for country in EXP.columns if country != 'Euro area'}
    
    # vypocet DISSIM pro kazdou zemi
    #num_years = len(EXP.index)  # pro ziskani celkoveho poctu T
    for year in EXP.index:
        for country in dissim_sums.keys():
            # absolutni diference
            dissim_A = abs(SITCA_SHARE.loc[year, country] - EURO_SITCA_SHARE[year])
            dissim_B = abs(SITCB_SHARE.loc[year, country] - EURO_SITCB_SHARE[year])
            dissim_C = abs(SITCC_SHARE.loc[year, country] - EURO_SITCC_SHARE[year])
            
            # suma absolutnich diferenci
            dissim = dissim_A + dissim_B + dissim_C
            dissim_sums[country] += dissim
    result = pd.Series(dissim_sums)
    
    return result
dissim_results = vypocet_dissim(SITC1, SITC3, SITC68, EXP)


explanatory_data = pd.DataFrame(mean_open.items(), columns=['Country', 'OPEN'])
explanatory_data.set_index('Country', inplace=True)
explanatory_data['SYMMETRY'] = symmetry
explanatory_data['TRADE'] = trade_result
explanatory_data['Y'] = country_volatilities
explanatory_data['DISSIM'] = pd.to_numeric(dissim_results, errors = 'coerce') 
explanatory_data['SIZE'] = pd.to_numeric(size, errors = 'coerce') 


modela = ols('Y ~ SYMMETRY + DISSIM + TRADE + OPEN', data = explanatory_data).fit()
print(modela.summary())


modelb = ols('Y ~ SYMMETRY + DISSIM', data = explanatory_data).fit()
print(modela.summary())


# Heteroskedasticita - Breusch-Pagan test
bp_test = het_breuschpagan(model1a.resid, model.model.exog)
print("\nBreusch-Pagan test heteroskedasticity:")
labels = ['LM statistic', 'LM-test p-value', 'F-statistic', 'F-test p-value']
print(dict(zip(labels, bp_test)))

# Normalita rezidui - Shapiro-Wilk test
_, p_value = stats.shapiro(model1a.resid)
print("\nShapiro-Wilk test normality:")
print(f"p-value: {p_value}")


# Heteroskedasticita - Breusch-Pagan test
bp_test = het_breuschpagan(model1b.resid, model.model.exog)
print("\nBreusch-Pagan test heteroskedasticity:")
labels = ['LM statistic', 'LM-test p-value', 'F-statistic', 'F-test p-value']
print(dict(zip(labels, bp_test)))

# Normalita rezidui - Shapiro-Wilk test
_, p_value = stats.shapiro(model1b.resid)
print("\nShapiro-Wilk test normality:")
print(f"p-value: {p_value}")


# Korelacni matice
correlation_matrix = explanatory_data[['SYMMETRY', 'DISSIM', 'TRADE', 'SIZE','OPEN','Y']].corr()
sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm')
plt.title('Korelační matice proměnných modelu 1')
plt.show()


# vypocet SYMMETRY a DISSIM dle period
periods = [
    (2011, 2013),
    (2014, 2016),
    (2017, 2019),
    (2020, 2022)
]


#SYMMETRY
def calculate_symmetry_for_periods(gdp_transposed, periods):
    symmetry = {}
    for start_year, end_year in periods:
        # sladeni indexu
        start_year_str = str(start_year)
        end_year_str = str(end_year)
        
        # vyber dat pro vypocet
        period_data = gdp_transposed.loc[start_year_str:end_year_str]
        
        period_symmetry = {}
        for country in period_data.columns:
            if country != 'Euro area':  # preskocit 'Euro area' 
                period_symmetry[country] = vypocet_symmetry(period_data[country], period_data['Euro area'])
        symmetry[f"{start_year}-{end_year}"] = period_symmetry

    return pd.DataFrame(symmetry)


#DISSIM
def calculate_dissim_for_periods(SITCA, SITCB, SITCC, EXP_bil, periods):
    dissim_values = {}

    for start_year, end_year in periods:
        # Select data for the current period
        period_SITCA = SITCA.loc[str(start_year):str(end_year)]
        period_SITCB = SITCB.loc[str(start_year):str(end_year)]
        period_SITCC = SITCC.loc[str(start_year):str(end_year)]
        period_EXP_bil = EXP_bil.loc[str(start_year):str(end_year)]

        # Calculate DISSIM for the current period using the original function
        period_dissim = vypocet_dissim(period_SITCA, period_SITCB, period_SITCC, period_EXP_bil)

        # Store the result for this period
        dissim_values[f"{start_year}-{end_year}"] = period_dissim

    # Convert the results to a DataFrame
    dissim_df = pd.DataFrame(dissim_values)

    dissim_df = dissim_df[['2011-2013', '2014-2016', '2017-2019', '2020-2022']]

    return dissim_df

symmetry_results = calculate_symmetry_for_periods(gdp_transposed, periods)
dissim_results = calculate_dissim_for_periods(SITC1, SITC3, SITC68, EXP, periods)


# vypocet OCA indexu 2011-2022
OCA_wholeperiod = model1b.predict(explanatory_data)
print(OCA_wholeperiod)


def calculate_oca_index_for_periods(model, symmetry_results, dissim_results):
    # vytvoreni uloziste
    oca_index = {}
    # stejne indexovani
    countries = symmetry_results.index
    # funkce pro vypocet OCA indexu dle period
    for period in symmetry_results.columns:
        X = pd.DataFrame({
            'SYMMETRY': symmetry_results[period],
            'DISSIM': dissim_results[period]
        }, index=countries)

        # koeficienty nejlepsiho modelu jako vahy
        oca_index[period] = model1b.predict(X)

    # vysledky jako dataframe
    oca_index_df = pd.DataFrame(oca_index)
    return oca_index_df

# aplikace funkce
oca_index_results = calculate_oca_index_for_periods(
    model1b, 
    symmetry_results, 
    dissim_results
)


#graf DISSIM
ceske_nazvy = {
    'Czechia': 'Česká republika',
    'Poland': 'Polsko',
    'Hungary': 'Maďarsko',
    'Slovakia': 'Slovensko'
}

plt.figure(figsize=(5, 4))
selected_countries = ['Czechia', 'Poland', 'Hungary','Slovakia']
x_labels = [f'{start}-{end}' for start, end in periods]
for country in selected_countries:
    values = dissim_results.loc[country]
    plt.plot(range(len(periods)), values, marker='o', label=ceske_nazvy[country])

plt.title('Hodnoty proměnné DISSIM', pad=20)
plt.xlabel('Časové období')
plt.ylabel('DISSIM hodnota')
plt.grid(True, linestyle='--', alpha=0.7)
plt.legend()
plt.xticks(range(len(periods)), x_labels)
plt.figtext(0.99, 0.01,
            'Výpočet: Suma absolutních rozdílů v podílu zemědělství, těžby a průmyslu zemí i a j (EMU) na celkovém exportu',
            ha='right', va='bottom',
            bbox=dict(facecolor='white', edgecolor='none', alpha=0.8),
            fontsize=4,
            style='italic')
plt.tight_layout()
plt.show()


#graf SYMMETRY
plt.figure(figsize=(5, 4))
for country in selected_countries:
    values = symmetry_results.loc[country]
    plt.plot(range(len(periods)), values, marker='o', label=ceske_nazvy[country])

plt.title('Hodnoty proměnné SYMMETRY', pad=20)
plt.xlabel('Časové období')
plt.ylabel('SYMMETRY hodnota')
plt.grid(True, linestyle='--', alpha=0.7)
plt.legend()
plt.xticks(range(len(periods)), x_labels)

plt.figtext(0.99, 0.01, 
            'Výpočet: směrodatná odchylka rozdílu v logaritmu změny reálného výstupu v zemi i a j (EMU)',
            ha='right', va='bottom', 
            bbox=dict(facecolor='white', edgecolor='none', alpha=0.8),
            fontsize=4,
            style='italic')
plt.tight_layout()
plt.show()