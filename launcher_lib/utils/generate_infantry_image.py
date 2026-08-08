import numpy as np
import cv2
import os

basepath = 'image/all_row_images/wiki/12333.png'
outpath = 'image/all_row_images/wiki/show'
image = cv2.imread(basepath)

startx = 0
starty = 0
for i in range(10):
    for j in range(3):
        newimage = image[startx + i * 210:startx + (i+1) * 210, starty + j * 420:starty + (j+1) * 420]
        width = newimage.shape[1]
        newimage = newimage[:, 25:width-25]
        cv2.imwrite(f'{outpath}/{i}_{j}.webp', newimage)
        