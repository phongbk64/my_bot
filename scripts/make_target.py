#!/usr/bin/env python3
"""Generate printable ArUco SVGs at physical size plus a board layout in metres."""
import argparse
from pathlib import Path
import cv2
import yaml


def marker_rects(marker_id, x, y, side):
    dictionary=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_6X6_250)
    cells=cv2.aruco.drawMarker(dictionary,marker_id,8)
    step=side/8
    return ''.join(f'<rect x="{x+c*step:.6f}" y="{y+r*step:.6f}" width="{step:.6f}" height="{step:.6f}" fill="black"/>'
                   for r in range(8) for c in range(8) if cells[r,c]==0)


def svg(width,height,content):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.6f}mm" height="{height:.6f}mm" '
            f'viewBox="0 0 {width:.6f} {height:.6f}">'
            f'<rect width="100%" height="100%" fill="white"/>{content}</svg>\n')


def generate(target, output):
    p=yaml.safe_load(Path(target).read_text())
    required=['marker_size','delta_width_qr_center','delta_height_qr_center',
              'delta_width_circles','delta_height_circles','circle_radius']
    if any(float(p[k])<=0 for k in required):raise ValueError('All dimensions must be positive')
    output=Path(output)
    if output.exists():raise ValueError('Output already exists; choose a new directory')
    output.mkdir(parents=True)
    side=float(p['marker_size'])*1000
    for marker_id in [1,2,3,4]:
        content=marker_rects(marker_id,20,20,side)
        content+=f'<text x="20" y="{side+32}" font-size="4">DICT_6X6_250 ID {marker_id} | black square {side:g} mm | print 100%</text>'
        (output/f'marker_{marker_id}.svg').write_text(svg(side+40,side+45,content))
    half_w=float(p['delta_width_qr_center'])*1000
    half_h=float(p['delta_height_qr_center'])*1000
    width,height=2*half_w+side+40,2*half_h+side+40
    cx,cy=width/2,height/2
    drawing=f'<rect x="1" y="1" width="{width-2}" height="{height-2}" fill="none" stroke="black" stroke-width="1"/>'
    for marker_id,sx,sy in [(1,-1,-1),(2,1,-1),(3,-1,1),(4,1,1)]:
        drawing+=marker_rects(marker_id,cx+sx*half_w-side/2,cy+sy*half_h-side/2,side)
    for sx in [-1,1]:
        for sy in [-1,1]:
            x=cx+sx*float(p['delta_width_circles'])*500
            y=cy+sy*float(p['delta_height_circles'])*500
            drawing+=f'<circle cx="{x}" cy="{y}" r="{float(p["circle_radius"])*1000}" fill="none" stroke="red" stroke-width="1"/>'
    drawing+=f'<text x="20" y="{height-7}" font-size="5">Layout {width:g} x {height:g} mm | red circles are THROUGH HOLES | front view</text>'
    (output/'board_layout.svg').write_text(svg(width,height,drawing))
    (output/'PRINT_INSTRUCTIONS.txt').write_text(
        f'Print marker_1.svg through marker_4.svg at ACTUAL SIZE / 100 percent.\n'
        f'Black marker edge must measure {side:g} mm after printing. Disable Fit to page.\n'
        f'SVG paper size per marker is {side+40:g} x {side+45:g} mm; use paper large enough.\n'
        f'Board outer layout: {width:g} x {height:g} mm. Full-board SVG may need a plotter.\n'
        f'Or attach the four individual markers to a rigid flat board at the measured centre positions.\n'
        f'Red circles are real through holes, not printed graphics.\n'
        f'Front view IDs: upper left 1, upper right 2, lower left 3, lower right 4.\n'
        f'Confirm every physical dimension against your target YAML before recording.\n')
    print('Printable markers and full board layout:',output.resolve())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target',required=True);parser.add_argument('--output',required=True)
    args=parser.parse_args()
    try:generate(args.target,args.output)
    except (ValueError,KeyError,OSError) as error:parser.exit(1,str(error)+'\n')
