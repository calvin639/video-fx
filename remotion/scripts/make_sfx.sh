#!/bin/zsh
# Synthesise the variety-show sound effects with ffmpeg (no AI spend, no licences).
# Output: public/sfx/*.wav. Re-run any time; files are gitignored.
set -e
cd "${0:A:h}/.."
mkdir -p public/sfx
f() { ffmpeg -v error -y -f lavfi -i "$1" ${@:3} "public/sfx/$2.wav"; }

# whoosh: noise swept through a rising band-pass, fade in/out
f "anoisesrc=d=0.45:c=pink:a=0.9" whoosh -af "bandpass=f=900:w=1200,afade=t=in:d=0.2,afade=t=out:st=0.25:d=0.2,volume=2"
# zoom hit: short low thump + click
f "aevalsrc='0.9*sin(2*PI*(140-90*t)*t)*exp(-9*t)+0.4*sin(2*PI*1800*t)*exp(-60*t)':d=0.5" hit
# boing: sine whose pitch wobbles down
f "aevalsrc='0.6*sin(2*PI*(300+120*sin(2*PI*14*t)*exp(-3*t))*t)*exp(-2.5*t)':d=0.8" boing
# freeze: glassy high shimmer descending
f "aevalsrc='0.35*(sin(2*PI*(2600-1400*t)*t)+sin(2*PI*(3900-2000*t)*t))*exp(-3*t)':d=0.9" freeze
# drip: water-drop "bloop" (sweat drop)
f "aevalsrc='0.7*sin(2*PI*(500+1600*t)*t)*exp(-14*t)':d=0.35" drip
# ding: bell
f "aevalsrc='0.5*(sin(2*PI*1320*t)+0.5*sin(2*PI*2640*t)+0.25*sin(2*PI*3960*t))*exp(-4*t)':d=1.2" ding
# stamp: heavy thud + rattle
f "aevalsrc='1.0*sin(2*PI*(90-40*t)*t)*exp(-12*t)+0.25*sin(2*PI*220*t)*exp(-20*t)':d=0.6" stamp
# tick: clock tick for the mission timer
f "aevalsrc='0.6*sin(2*PI*2200*t)*exp(-120*t)':d=0.08" tick
# pop: bubble pop for thought bubbles
f "aevalsrc='0.7*sin(2*PI*(900-600*t)*t)*exp(-30*t)':d=0.2" pop
# sad trombone-ish: three descending saw-ish notes
f "aevalsrc='0.35*(sin(2*PI*(if(lt(t,0.35),392,if(lt(t,0.7),370,349)))*t)+0.4*sin(4*PI*(if(lt(t,0.35),392,if(lt(t,0.7),370,349)))*t))*if(lt(t,1.05),1,exp(-6*(t-1.05)))':d=1.6" wahwah
# fanfare: rising major arpeggio
f "aevalsrc='0.4*sin(2*PI*(if(lt(t,0.12),523,if(lt(t,0.24),659,if(lt(t,0.36),784,1047))))*t)*if(lt(t,0.36),1,exp(-2.5*(t-0.36)))':d=1.3" fanfare
ls public/sfx
