import numpy as np
import matplotlib.pyplot as plt

dict_bounds = {
    1: [0, 0.2, 0.5, 1, 2, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 90, 100, 120],
    3: [0, 1, 5, 10, 15, 20, 25, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 140, 160, 180],
    6: [0, 1, 5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 120, 140, 160, 180, 200, 220, 240, 270],
    12: [0, 2, 10, 20, 30, 40, 60, 80, 100, 120, 140, 160, 180, 200, 225, 250, 275, 300, 325, 350, 400],
    24: [0, 2, 10, 20, 40, 60, 80, 100, 125, 150, 175, 200, 225, 250, 275, 300, 325, 350, 400, 450, 500],
    }

def f_alpha(prec_radar_max, dizionario, chiave):
    alpha_min = 0.09
    alpha_mid = 0.12
    alpha_max = 0.22
    
    if chiave in [12, 24]:
        alpha_min = 0.15
        alpha_mid = 0.18
    
    if chiave in [12, 24]:
        x = np.array([0, dizionario[chiave][-12], dizionario[chiave][-1]])
    else:
        x = np.array([0, dizionario[chiave][-7], dizionario[chiave][-1]])
        
    y = np.array([alpha_min, alpha_mid, alpha_max])
    
    ### RankWarning: Polyfit may be poorly conditioned --> deg è troppo alto, ma mi serve
    c = np.polyfit(x, y, deg=2)
    p = np.poly1d(c)
    
    alpha = np.clip(p(prec_radar_max), a_min=alpha_min, a_max=alpha_max)

    return alpha


# for cum in [1, 3, 6, 12, 24]:
for cum in [24]:
    a = f_alpha(np.arange(dict_bounds[cum][0], dict_bounds[cum][-1]+10, 10), dict_bounds, cum)
    
    plt.plot(np.arange(dict_bounds[cum][0], dict_bounds[cum][-1]+10, 10), a)
    # plt.scatter([275], [0.11])
    # plt.scatter([275], [0.12])
    # plt.scatter([275], [0.13])
    # plt.scatter([275], [0.14])
    plt.title(cum)
    plt.show()
    plt.close()




