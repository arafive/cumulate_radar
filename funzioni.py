
import os

import numpy as np
import cartopy.crs as ccrs
import matplotlib.ticker as mticker
import matplotlib.image as mpimg

from matplotlib.offsetbox import OffsetImage, AnnotationBbox

from random import sample

from datetime import timedelta

from cartopy.io.shapereader import Reader
from cartopy.feature import ShapelyFeature
from cartopy.mpl.gridliner import LongitudeFormatter
from cartopy.mpl.gridliner import LatitudeFormatter

from random import sample

def scale_bar(ax, length, location=(0.5, 0.05), linewidth=3):
    """
    ax is the axes to draw the scalebar on.
    length is the length of the scalebar in km.
    location is center of the scalebar in axis coordinates.
    (ie. 0.5 is the middle of the plot)
    linewidth is the thickness of the scalebar.
    
    https://stackoverflow.com/questions/32333870/how-can-i-show-a-km-ruler-on-a-cartopy-matplotlib-plot
    
    """
    # TODO creane una usando haversine
    
    #Get the limits of the axis in lat long
    llx0, llx1, lly0, lly1 = ax.get_extent(ccrs.PlateCarree())
    #Make tmc horizontally centred on the middle of the map,
    #vertically at scale bar location
    sbllx = (llx1 + llx0) / 2
    sblly = lly0 + (lly1 - lly0) * location[1]
    tmc = ccrs.TransverseMercator(sbllx, sblly)
    #Get the extent of the plotted area in coordinates in metres
    x0, x1, y0, y1 = ax.get_extent(tmc)
    #Turn the specified scalebar location into coordinates in metres
    sbx = x0 + (x1 - x0) * location[0]
    sby = y0 + (y1 - y0) * location[1]

    #Generate the x coordinate for the ends of the scalebar
    bar_xs = [sbx - length * 500, sbx + length * 500]
    #Plot the scalebar
    ax.plot(bar_xs, [sby, sby], transform=tmc, color='k', linewidth=linewidth, zorder=100)
    #Plot the scalebar label
    ax.text(sbx, sby + 500, str(length) + ' km', transform=tmc, zorder=100, fontsize=6, horizontalalignment='center', verticalalignment='bottom')


def f_shapefile(ax, plotta_aree_allertamento, plotta_comprensori):
    ax.add_feature(ShapelyFeature(Reader('./../shapefile/gadm41_ITA_shp/gadm41_ITA_0.shp').geometries(), ccrs.PlateCarree(), facecolor='none', edgecolor='black', lw=0.6), alpha=1, zorder=0)
    ax.add_feature(ShapelyFeature(Reader('./../shapefile/gadm41_ITA_shp/gadm41_ITA_1.shp').geometries(), ccrs.PlateCarree(), facecolor='none', edgecolor='black', lw=0.3), alpha=1, zorder=0)
    
    for cartella_stato in [x for x in os.listdir('./../shapefile') if x.startswith('gadm41')]:
        stato = cartella_stato.split('_')[1]
        if stato == 'ITA':
            continue
        else:
            ax.add_feature(ShapelyFeature(Reader(f'./../shapefile/gadm41_{stato}_shp/gadm41_{stato}_0.shp').geometries(), ccrs.PlateCarree(), facecolor='none', edgecolor='black', lw=0.6), alpha=1, zorder=0)

    if plotta_aree_allertamento:
        ax.add_feature(ShapelyFeature(Reader('./../shapefile/AreeAllerta/ZoneAllertaLiguria_wgs84_epsg4326.shp').geometries(), ccrs.PlateCarree(), facecolor='none', edgecolor='black', lw=0.3), alpha=1, zorder=0)
    if plotta_comprensori:
        ax.add_feature(ShapelyFeature(Reader('./../shapefile/Comprensori_idrologici/ComprensoriIdrologici_Roya_wgs84_epsg4326.shp').geometries(), ccrs.PlateCarree(), facecolor='none', edgecolor='black', lw=0.1), alpha=1, zorder=0)


def f_gridlines(ax):
    cardinal_labels = {"east": "", "west": "", "north": "", "south": ""}
    longitude_formatter = LongitudeFormatter(cardinal_labels=cardinal_labels, degree_symbol="")
    latitude_formatter = LatitudeFormatter(cardinal_labels=cardinal_labels, degree_symbol="")

    gl = ax.gridlines(
        crs=ccrs.PlateCarree(),
        draw_labels=['left', 'bottom'],
        ylabel_style = {'size': 6},
        xlabel_style = {'size': 6},
        xformatter=longitude_formatter,
        yformatter=latitude_formatter,
        # linewidth=0,
        linewidth=0.4,
        alpha=0.3,
        linestyle='--'
        )
    
    auto_xticks = [float(x.get_text()) for x in ax.get_xticklabels()]
    auto_yticks = [float(x.get_text()) for x in ax.get_yticklabels()]
    
    gl.xlocator = mticker.FixedLocator(auto_xticks)
    gl.ylocator = mticker.FixedLocator(auto_yticks)

    ax.set_xticks(auto_xticks[1:-1], crs=ccrs.PlateCarree())
    ax.set_yticks(auto_yticks[1:-1], crs=ccrs.PlateCarree())
    ax.tick_params(axis='both', labelbottom=False, labelleft=False, length=3)
    

def f_logo(ax):
    logo = mpimg.imread('./logo/logo.png')
    imagebox = OffsetImage(logo, zoom=0.12)
    ab = AnnotationBbox(imagebox,
                        (1.04, 1.067),
                        zorder=10,
                        frameon=False,
                        pad=0,
                        xycoords='axes fraction',
                        boxcoords='axes fraction')

    ax.add_artist(ab)
    

def f_alpha(prec_radar_max, dizionario, chiave):
    ### Bisogna battere lui (vacci da Opera) --> https://dewatermark.ai/it
    alpha_min = 0.1
    alpha_mid = 0.12
    alpha_max = 0.25
    
    if chiave in [12, 24]:
        alpha_min = 0.13
        alpha_mid = 0.16
    
    if chiave in [12, 24]:
        x = np.array([0, dizionario[chiave][-13], dizionario[chiave][-1]])
    else:
        x = np.array([0, dizionario[chiave][-8], dizionario[chiave][-1]])
    
    y = np.array([alpha_min, alpha_mid, alpha_max])
    
    ### RankWarning: Polyfit may be poorly conditioned --> se deg è troppo alto, ma mi serve
    c = np.polyfit(x, y, deg=2)
    p = np.poly1d(c)
    
    alpha = np.round(np.clip(p(int(prec_radar_max)), a_min=alpha_min, a_max=alpha_max), 4)
    # print(int(prec_radar_max), alpha)

    return alpha
    

def f_filigrana(ax, alpha):
    # https://www.diyphotography.net/google-proposes-solution-makes-watermarks-difficult-remove/
    
    file_filigrana_1 = './filigrana/filigrana_13_1.png'
    file_filigrana_2 = './filigrana/filigrana_13_2.png'
    file_logo = './filigrana/filigrana_4.png'
    filigrana_1 = mpimg.imread(file_filigrana_1)
    filigrana_2 = mpimg.imread(file_filigrana_2)
    logo = mpimg.imread(file_logo)

    righe_x = 7 # 7, 4
    righe_y = 7 # 7, 4
    zoom = 0.018
    
    lista_x = list(np.linspace(0.075, 0.9, righe_x))
    lista_y = list(np.linspace(0.95, 0.1, righe_y))
    
    for ind_x, x in enumerate(lista_x):
        for ind_y, y in enumerate(lista_y):
            random_fil = sample([1, 2], 1)[0]
            
            ### Per plottarli tutti togli l'if
            ### Per farli sfalzati metti == 0 o != 0
            if (ind_x + ind_y) % 2 != 0:
                zoom = 0.018
                if random_fil == 1:
                    imagebox_fil = OffsetImage(filigrana_1, zoom=zoom, alpha=alpha)
                else:
                    imagebox_fil = OffsetImage(filigrana_2, zoom=zoom, alpha=alpha)
                
                fil = AnnotationBbox(imagebox_fil,
                                     (x, y),
                                     zorder=1000,
                                     frameon=False,
                                     xycoords='axes fraction',
                                     boxcoords='axes fraction')
            
                ax.add_artist(fil)
                
            else:
                ### Cambio lo zoom
                # zoom = np.round(zoom - zoom * 0.5, 4)

                ### Logo
                imagebox_logo = OffsetImage(logo, zoom=zoom - zoom * 0.3, alpha=alpha)
                log = AnnotationBbox(imagebox_logo,
                                     (x, y),
                                     zorder=100,
                                     frameon=False,
                                     xycoords='axes fraction', 
                                     boxcoords='axes fraction')
            
                ax.add_artist(log)
                
                ### Continua senza plottare niente
                # continue

def f_artsby(ax):
    file_artsby = './arts_by_3.png'
    img = mpimg.imread(file_artsby)
    if file_artsby == './arts_by_1.png':
        posizione, zoom = (1.16, -0.01), 0.012
    elif file_artsby == './arts_by_2.png':
        posizione, zoom = (1.17, 0.03), 0.008
    elif file_artsby == './arts_by_3.png':
        posizione, zoom = (1.163, 1.081), 0.0076
    
    imagebox = OffsetImage(img, zoom=zoom)
    ab = AnnotationBbox(imagebox,
                        posizione,
                        frameon=False,
                        clip_on=False,
                        pad=0,
                        zorder=10,
                        xycoords='axes fraction', 
                        boxcoords='axes fraction')
    
    ax.add_artist(ab)


def f_printa_tempo_trascorso(t_inizio, t_fine, nota=False):
    """Printa il tempo trascorso.
    
    Parameters
    ----------
    t_inizio : float
        Tempo iniziale generato con time.time().
    t_fine : float
        Tempo finale generato con time.time().

    """
    elapsed_tempo = timedelta(seconds=t_fine - t_inizio)
    
    giorni = f'{elapsed_tempo.days:01}'
    ore = f'{elapsed_tempo.seconds//3600:02}'
    minuti = f'{elapsed_tempo.seconds//60%60:02}'
    secondi = f'{elapsed_tempo.seconds%60:02}'
    millisecondi = elapsed_tempo.microseconds / 1000
    
    msg = f'\n>>> {int(secondi)}.{int(millisecondi)} sec'

    if int(minuti) > 0:
        msg = f'\n>>> {minuti}:{secondi} min'
    
    if int(ore) > 0:
        msg = f'\n>>> {ore}:{minuti}:{secondi} ore'
    
    if int(giorni) > 0:
        if int(giorni) == 1:
            msg = f'\n>>> {giorni} giorno, {ore}:{minuti}:{secondi} ore'
        else:
            msg = f'\n>>> {giorni} giorni, {ore}:{minuti}:{secondi} ore'
    
    if nota:
        msg = msg[:4] + f' {nota}: ' + msg[5:]
        
    print(msg)
    
    
def f_colorbar_arpal(cosa_voglio):
    colori = np.array([
        [255, 255, 255],
        [255, 255, 255],
        [224, 235, 255],
        [181, 201, 255],
        [142, 178, 255],
        [127, 150, 255],
        [99, 112, 247],
        [0, 159, 30],
        [60, 188, 61],
        [185, 249, 110],
        [255, 249, 20],
        [250, 200, 30],
        [235, 150, 40],
        [250, 60, 60],
        [205, 0, 90],
        [180, 0, 180],
        [150, 0, 200],
        [160, 100, 220],
        [190, 140, 200],
        [225, 175, 195],
        [225, 200, 190],
        [240, 220, 225],
        ])
    
    dict_bounds = {
        1: [0, 0.2, 0.5, 1, 2, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 90, 100, 120],
        3: [0, 1, 5, 10, 15, 20, 25, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 140, 160, 180],
        6: [0, 1, 5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 120, 140, 160, 180, 200, 220, 240, 270],
        12: [0, 2, 10, 20, 30, 40, 60, 80, 100, 120, 140, 160, 180, 200, 225, 250, 275, 300, 325, 350, 400],
        24: [0, 2, 10, 20, 40, 60, 80, 100, 125, 150, 175, 200, 225, 250, 275, 300, 325, 350, 400, 450, 500],
        }

    if cosa_voglio == 'colori':
        return colori
    elif cosa_voglio == 'bounds':
        return dict_bounds
    

def f_coordinate(zona):
    zona = zona.lower()
    print(zona)
    
    if zona == 'italia':
        return (5.605, 19.0, 35.255, 47.575)
    elif zona == 'nord italia':
        return (6.5, 14.0, 43.6, 47.2)
    elif zona == 'abruzzo':
        return (12.9, 14.9, 41.6, 43.0)
    elif zona == 'basilicata':
        return (15.3, 16.9, 39.75, 41.2)
    elif zona == 'calabria':
        return (15.3, 17.3, 37.7, 40.3)
    elif zona == 'campania':
        return (13.6, 15.9, 39.85, 41.6)
    elif zona == 'emilia romagna':
        return (9.0, 12.8, 43.6, 45.4)
    elif zona == 'friuli venezia giulia':
        return (12.2, 14.0, 45.5, 46.7)
    elif zona == 'lazio':
        return (11.3, 14.2, 41.1, 42.9)
    elif zona == 'liguria':
        return (7.2, 10.5, 43.1, 45.4)
    elif zona == 'lombardia':
        return (8.2, 11.7, 44.5, 46.7)
    elif zona == 'marche':
        return (11.6, 14.2, 42.5, 44.2)
    elif zona == 'molise':
        return (13.9, 15.2, 41.25, 42.15)
    elif zona == 'piemonte':
        return (6.5, 9.5, 43.8, 46.6)
    elif zona == 'puglia':
        return (14.75, 18.65, 39.6, 42.1)
    elif zona == 'sardegna':
        return (7.9, 10.1, 38.7, 41.5)
    elif zona == 'sicilia':
        return (11.8, 16, 36.4, 38.9)
    elif zona == 'toscana':
        return (9.4, 12.6, 42.25, 44.55)
    elif zona == 'trentino alto adige':
        return (10.25, 12.55, 45.6, 47.2)
    elif zona == 'umbria':
        return (11.8, 13.3, 42.25, 43.75)
    elif zona == 'valle daosta':
        return (6.5, 8.2, 45.3, 46.1)
    elif zona == 'veneto':
        return (10.4, 13.3, 44.7, 46.8)
    
    else:
        err = f'zona {zona} non trovata. Riprova.'
        raise Exception(err)
    
