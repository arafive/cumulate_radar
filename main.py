
import os
import ast
import time
import warnings
import rasterio
import configparser
import multiprocessing

warnings.simplefilter('ignore', UserWarning)

import numpy as np
import pandas as pd
import cartopy.crs as ccrs

import matplotlib.pyplot as plt
import matplotlib.font_manager as mfont

from matplotlib.colors import LinearSegmentedColormap
from matplotlib.colors import BoundaryNorm

lista_possibili_cartelle_main = [
    '/media/daniele/Daniele2TB/test/cumulate_radar',
    '/run/media/daniele.carnevale/Daniele2TB/test/cumulate_radar',
]

from funzioni import scale_bar
from funzioni import f_shapefile
from funzioni import f_gridlines
from funzioni import f_logo
from funzioni import f_alpha
from funzioni import f_filigrana
from funzioni import f_artsby
from funzioni import f_printa_tempo_trascorso
from funzioni import f_colorbar_arpal
from funzioni import f_coordinate

cartella_main = [x for x in lista_possibili_cartelle_main if os.path.exists(x)][0]
os.chdir(cartella_main)

font_da_usare = 'Helvetica' # Helvetica, NotesEsa
font_files = mfont.findSystemFonts(fontpaths=f'./font/{font_da_usare}')
for font_file in font_files:
    mfont.fontManager.addfont(font_file)

plt.rc('font', family=font_da_usare, weight='normal', size=8)

# %% Parametri dal file di configurazione
config = configparser.ConfigParser()
config.read('./config.ini')

lista_possibili_cartelle_tiff = [
    '/mnt/ARC_STORICO/RADAR/ARCHIVIO_RADAR_DPC/MCM', # DPC
    # '/mnt/ARC_STORICO/RADAR/ARCHIVIO_RADAR_MCM', # Francesco (???)
    '/media/daniele/Daniele2TB/varie/piccolo_ARC_STORICO/RADAR/ARCHIVIO_RADAR_DPC/MCM'
]

cartella_tiff = [x for x in lista_possibili_cartelle_tiff if os.path.exists(x)][0]

data_inizio_LOCAL = pd.to_datetime(config.get('CONFIG', 'data_inizio_LOCAL'))
data_fine_LOCAL   = pd.to_datetime(config.get('CONFIG', 'data_fine_LOCAL'))
lista_tempi_LOCAL = pd.date_range(data_inizio_LOCAL, data_fine_LOCAL, freq='1h')

data_inizio_UTC = pd.to_datetime(data_inizio_LOCAL.tz_localize('Europe/Rome').tz_convert('UTC'))
data_fine_UTC   = pd.to_datetime(data_fine_LOCAL.tz_localize('Europe/Rome').tz_convert('UTC'))
lista_tempi_UTC = pd.date_range(data_inizio_UTC, data_fine_UTC, freq='1h')

coordinate               = f_coordinate(config.get('CONFIG', 'zona'))
plotta_aree_allertamento = config.getboolean('CONFIG', 'plotta_aree_allertamento')
plotta_comprensori       = config.getboolean('CONFIG', 'plotta_comprensori')
plotta_filigrana         = config.getboolean('CONFIG', 'plotta_filigrana')
plotta_grigliato         = config.getboolean('CONFIG', 'plotta_grigliato')
plotta_artsby            = False

evento = config.getboolean('CONFIG', 'evento')
ore_1  = config.getboolean('CONFIG', 'ore_1')
ore_3  = config.getboolean('CONFIG', 'ore_3')
ore_6  = config.getboolean('CONFIG', 'ore_6')
ore_12 = config.getboolean('CONFIG', 'ore_12')
ore_24 = config.getboolean('CONFIG', 'ore_24')

# %% Parametri fissi
titolo_principale = 'Precipitazione cumulata da radar e pluviometri'

# xb, yb, fsize = 0.666, 0.145, 6
xb, yb, fsize = 0.683, 0.145, 5

# %% Creazione della cartella di output
str_data_inizio_LOCAL = str(data_inizio_LOCAL).split()[0]
str_data_fine_LOCAL = str(data_fine_LOCAL).split()[0]

if data_inizio_LOCAL.year == data_inizio_LOCAL.year:
    if data_inizio_LOCAL.month == data_inizio_LOCAL.month:
        str_data_fine_LOCAL  = str_data_fine_LOCAL .split('-')[2]
    else:
        str_data_fine_LOCAL  = str_data_fine_LOCAL .split('-', 1)[1]
    
nome_evento = f'{str_data_inizio_LOCAL}_{str_data_fine_LOCAL}'

cartella_output_figure = f'{cartella_main}/output/evento_{nome_evento}'
print(f'\n{cartella_output_figure}\n')
os.makedirs(cartella_output_figure, exist_ok=True)
os.system(f'cp config.ini {cartella_output_figure}/.')

# %% Core script

t_inizio = time.time()

### Creazione dizionario subset
lista_percorsi_tiff = []

for t_UTC in lista_tempi_UTC:
    percorso = f'{cartella_tiff}/{t_UTC.year}/{t_UTC.month:02d}/{t_UTC.day:02d}/mcm1_{t_UTC.year}{t_UTC.month:02d}{t_UTC.day:02d}{t_UTC.hour:02d}{t_UTC.minute:02d}.tif'
    assert os.path.exists(percorso), f'{percorso} non esiste'
    lista_percorsi_tiff.append(percorso)

del (t_UTC, percorso)

dict_data      = {x: None for x in lista_tempi_UTC}
dict_data_orig = {x: None for x in lista_tempi_UTC}

for percorso, tempo_UTC in zip(lista_percorsi_tiff, lista_tempi_UTC):

    with rasterio.open(percorso) as src:
        data      = src.read(1)  # Legge la prima banda
        
        if os.path.exists(f"{cartella_output_figure}/{str(tempo_UTC).split('+')[0].replace(' ', '_').replace(':', '-')}.png"):
            continue
        
        # print(tempo_UTC)
        # plt.imshow(data)
        # plt.title(str(tempo_UTC))
        # plt.savefig(f"{cartella_output_figure}/{str(tempo_UTC).split('+')[0].replace(' ', '_').replace(':', '-')}.png", dpi=300, format='png', bbox_inches='tight')
        # plt.close()
        # continue
    
        data[data == -9999.0] = 0
        
        data_orig = src.read(1)
        data_orig = np.where(data_orig == -9999.0, 0, 1)
        
        transform = src.transform  # Matrice di trasformazione affine
        # crs = src.crs  # Sistema di riferimento delle coordinate
        altezza, larghezza = data.shape  # Prendo le dimensioni
        
        ### Per avere informazioni sui metadati (non mi servono, li commento)
        # meta = src.meta
        # profile = src.profile
        # tags = src.tags()
        
    ### Prendo gli indici di ogni cella
    righe, colonne = np.meshgrid(np.arange(altezza), np.arange(larghezza), indexing='ij')

    ### Converto questi indici in coordinate
    lon, lat = rasterio.transform.xy(transform, righe, colonne, offset='center')
    lon, lat = np.reshape(lon, (altezza, larghezza)), np.reshape(lat, (altezza, larghezza))
    
    ### Estraggo solo quello che riguarda "coordinate"
    mask = (lat >= coordinate[2]) & (lat <= coordinate[3]) & (lon >= coordinate[0]) & (lon <= coordinate[1])

    sub_righe, sub_colonne = np.where(mask)
    sub_righe_min, sub_righe_max = sub_righe.min(), sub_righe.max()
    sub_colonne_min, sub_colonne_max = sub_colonne.min(), sub_colonne.max()
    
    sub_data_2D = data[sub_righe_min:sub_righe_max + 1, sub_colonne_min:sub_colonne_max + 1]
    sub_lat_2D = lat[sub_righe_min:sub_righe_max + 1, sub_colonne_min:sub_colonne_max + 1]
    sub_lon_2D = lon[sub_righe_min:sub_righe_max + 1, sub_colonne_min:sub_colonne_max + 1]
    
    dict_data[tempo_UTC]      = sub_data_2D
    dict_data_orig[tempo_UTC] = data_orig[sub_righe_min:sub_righe_max + 1, sub_colonne_min:sub_colonne_max + 1]

# %%
### Plot della cumulata totale
maschera_radar = np.zeros(dict_data_orig[tempo_UTC].shape)

if evento:
    print('Cumulata dell\'evento\n')
    data_tot = np.zeros(shape=sub_data_2D.shape)
    for tempo_UTC in lista_tempi_UTC:
        data_tot = data_tot + dict_data[tempo_UTC]
        maschera_radar = maschera_radar + dict_data_orig[tempo_UTC]

    ### Devo ridefinire la colorbar per la nuova scala di cumulate
    colorbar = [[color / 255 for color in liste] for liste in [list(x) for x in f_colorbar_arpal('colori')[1:-1]]]
    colorbar = LinearSegmentedColormap.from_list('colorbar_radar', colorbar, len(colorbar))
    colorbar.set_over(np.array(f_colorbar_arpal('colori')[-1]) / 255)
    norm = BoundaryNorm(f_colorbar_arpal('bounds')[24], colorbar.N)
    
    ### Plot
    fig = plt.figure(figsize=(6, 4))
    ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
    ax.set_extent(coordinate)
    
    plot_radar = ax.contourf(sub_lon_2D,
                             sub_lat_2D,
                             data_tot,
                             levels=f_colorbar_arpal('bounds')[24],
                             extend='max',
                             cmap=colorbar,
                             norm=norm,
                             zorder=-1)
    
    cbar = plt.colorbar(plot_radar,
                        drawedges=True,
                        pad=0.03,
                        ticks=f_colorbar_arpal('bounds')[24])
    
    cbar.set_label(f'mm/{len(dict_data)}h', fontsize=10)
    cbar.ax.tick_params(axis='y', which='both', length=0)
    cbar.ax.set_yticklabels(f_colorbar_arpal('bounds')[24][0:1] + [' ' if f_colorbar_arpal('bounds')[24][1:].index(x) % 2 == 0 else x for x in f_colorbar_arpal('bounds')[24][1:]])
    
    ### Righello --> scale ruler (distance scale)
    scale_bar(ax, 50, location=(0.11, 0.015), linewidth=1.5)
    
    # ### Grigliato
    if plotta_grigliato:
        f_gridlines(ax)
    
    ### Shapefile
    f_shapefile(ax, plotta_aree_allertamento, plotta_comprensori)
    
    ### Logo ARPAL
    f_logo(ax)
    
    ### Arts by
    if plotta_artsby:
        f_artsby(ax)
    
    ### Filigrana
    if plotta_filigrana:
        f_filigrana(ax, f_alpha(data_tot.max(), f_colorbar_arpal('bounds'), 24))
    
    ### Titolo
    str_tempo_0 = (lista_tempi_LOCAL[0] - pd.Timedelta(hours=1)).strftime('%H:%M %d-%m-%Y')
    str_tempo_1 = lista_tempi_LOCAL[-1].strftime('%H:%M %d-%m-%Y')
    plt.title(f"{titolo_principale}\nDalle {str_tempo_0.split()[0]} del {str_tempo_0.split()[1]} alle {str_tempo_1.split()[0]} del {str_tempo_1.split()[1]} locali", loc='left', fontsize=9)
    
    ### Box
    ax.text(xb, yb, f"Massimo su 1 km²: {int(data_tot.max().round(0))} mm", transform=fig.transFigure, color='black', fontsize=fsize, ha='center', bbox=dict(pad=1.5, facecolor='orange', edgecolor='black', linewidth=0.5, alpha=0.8))
    
    ### Maschera dei confini radar
    ax.imshow(np.ones(maschera_radar.shape),
              cmap='gray',
              alpha=np.where(maschera_radar == 0, 0.3, 0), # dove non c'è mai stato un dato valido, alpha=0.3, altrimenti trasparente
              transform=ccrs.PlateCarree(),
              origin='upper',
              extent=ax.get_extent())
    
    # TODO e dove "maschera_radar" non vale il massimo che faccio?
    
    ax.set_aspect('auto', adjustable=None)
    plt.savefig(f"{cartella_output_figure}/cumulata_intero_evento.png", dpi=300, format='png', bbox_inches='tight')
    # plt.show()
    plt.close()

# %%

## Plot delle cumulate in 1, 3, 6, 12, 24 ore
mask_cumulate = np.array([ore_1, ore_3, ore_6, ore_12, ore_24])
ore_cumulate = np.array([1, 3, 6, 12, 24])[mask_cumulate]

for cumulata in ore_cumulate:
    print(f'Cumulata {cumulata}h')
    cartella_output_figure_cum = f'{cartella_output_figure}/cumulata_{cumulata}h'
    os.makedirs(cartella_output_figure_cum, exist_ok=True)

    sr_tempi_LOCAL = pd.Series(range(len(lista_tempi_LOCAL)), index=lista_tempi_LOCAL)
    
    sr_tempi_LOCAL.index = sr_tempi_LOCAL.index - pd.Timedelta(seconds=1) # per prendere anche le 00 del giorno dopo
    gruppi_ore = list(sr_tempi_LOCAL.groupby(sr_tempi_LOCAL.index.floor(f'{cumulata}h')))
    
    # def f_cumulata(gruppo):
    for gruppo in gruppi_ore:
        
        lista_ore = gruppo[1].index
        lista_ore = lista_ore + pd.Timedelta(seconds=1)
        
        nome_png = f"{str(lista_ore[-1]).replace(' ', '_').replace(':', '-')}.png"
        if os.path.exists(f'{cartella_output_figure_cum}/{nome_png}'):
            print(f'{cartella_output_figure_cum}/{nome_png} esiste. Continuo.')
            continue
            # return
            
        data_tot = np.zeros(shape=sub_data_2D.shape)
        for ora in lista_ore:
            
            try:
                ora_UTC = ora.tz_localize('Europe/Rome').tz_convert('UTC')
            except Exception as e:
                ora_UTC = ora.tz_localize('Europe/Rome', ambiguous=True)
                print(f'\n>>> {e} <<<\n')
                
            data_tot = data_tot + dict_data[ora_UTC]
        
        ### Devo ridefinire la colorbar per la nuova scala di cumulate
        colorbar = [[color / 255 for color in liste] for liste in [list(x) for x in f_colorbar_arpal('colori')[1:-1]]]
        colorbar = LinearSegmentedColormap.from_list('colorbar_radar', colorbar, len(colorbar))
        colorbar.set_over(np.array(f_colorbar_arpal('colori')[-1]) / 255)
        norm = BoundaryNorm(f_colorbar_arpal('bounds')[cumulata], colorbar.N)
        
        ### Plot
        fig = plt.figure(figsize=(6, 4))
        ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
        ax.set_extent(coordinate)
        
        plot_radar = ax.contourf(sub_lon_2D,
                                 sub_lat_2D,
                                 data_tot,
                                 levels=f_colorbar_arpal('bounds')[cumulata],
                                 extend='max',
                                 cmap=colorbar,
                                 norm=norm,
                                 zorder=-1)
        
        cbar = plt.colorbar(plot_radar,
                            drawedges=True,
                            pad=0.03,
                            ticks=f_colorbar_arpal('bounds')[cumulata])
        
        cbar.set_label(f'mm/{len(lista_ore)}h', fontsize=10)
        cbar.ax.tick_params(axis='y', which='both', length=0)
        cbar.ax.set_yticklabels(f_colorbar_arpal('bounds')[cumulata][0:1] + [' ' if f_colorbar_arpal('bounds')[cumulata][1:].index(x) % 2 == 0 else x for x in f_colorbar_arpal('bounds')[cumulata][1:]])
        
        ### Righello --> scale ruler (distance scale)
        scale_bar(ax, 50, location=(0.11, 0.015), linewidth=1.5)
        
        # ### Grigliato
        if plotta_grigliato:
            f_gridlines(ax)
        
        ### Shapefile
        f_shapefile(ax, plotta_comprensori, plotta_aree_allertamento)
        
        ### Logo ARPAL
        f_logo(ax)
        
        ### Arts by
        if plotta_artsby:
            f_artsby(ax)
        
        ### Filigrana
        if plotta_filigrana:
            f_filigrana(ax, f_alpha(data_tot.max(), f_colorbar_arpal('bounds'), cumulata))
            
        ### Titolo
        if cumulata == 24:
            str_range_cumulata = f"del {lista_ore[0].strftime('%d-%m-%Y')}"
        else:
            str_range_cumulata = f"tra le {str(lista_ore[0] - pd.DateOffset(hours=1)).split()[-1].rsplit(':',1)[0]} e le {str(lista_ore[-1]).split()[-1].rsplit(':',1)[0]} del {lista_ore[0].strftime('%d-%m-%Y')} locali"
        
        plt.title(f'{titolo_principale}\n{str_range_cumulata}', loc='left', fontsize=9)
        
        ### Box
        ax.text(xb, yb, f"Massimo su 1 km²: {int(data_tot.max().round(0))} mm", transform=fig.transFigure, color='black', fontsize=fsize, ha='center', bbox=dict(pad=1.5, facecolor='orange', edgecolor='black', linewidth=0.5, alpha=0.8))

        ax.set_aspect('auto', adjustable=None)
        plt.savefig(f'{cartella_output_figure_cum}/{nome_png}', dpi=300, format='png', bbox_inches='tight')
        plt.close()

    # pool = multiprocessing.Pool(processes=int(config.get('CONFIG', 'job')))
    # pool.map(f_cumulata, gruppi_ore)
    # pool.close()
    # # pool.join() # Aspetta che tutti finiscano

f_printa_tempo_trascorso(t_inizio, time.time())

print('\n\nDone.')
