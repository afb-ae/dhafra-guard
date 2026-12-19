"""Experimental warm/bright color screening; not a trained fire detector."""
import cv2
import numpy as np

def screen(rgb,zone):
    hsv=cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV)
    mask=cv2.inRange(hsv,(0,100,185),(35,255,255))
    r,g,b=[rgb[:,:,i].astype(np.int16) for i in range(3)]
    mask[(r<g)|(g<b+20)|(r<b+65)]=0
    area=np.zeros(mask.shape,np.uint8); cv2.fillPoly(area,[zone],255)
    mask=cv2.bitwise_and(mask,area); mask=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    contours=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[-2]
    return [cv2.boundingRect(c) for c in contours if cv2.contourArea(c)>max(250,mask.size*.002)]
