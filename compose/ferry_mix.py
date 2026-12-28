# the desk of The Black Ferry: loudness, place and room for every part (run by the_black_ferry.py, or alone on its saved parts)
DB=dict(one=(-22,.55),one8=(-27,.5),hum=(-22.5,.45),hum8=(-20,.4),tun=(-22.5,.42),tun8=(-20.5,.38),top=(-20.5,.55),top8=(-20,.45),und=(-24.5,.5),bas=(-22,.4),thr=(-26,.3),hoh=(-18,.45),hoh8=(-23,.4),
    d_one=(-31,.4),d_hum=(-28.5,.3),d_hum8=(-24,.3),d_tun=(-27,.3),d_tun8=(-24.5,.3),d_top=(-28,.4),d_top8=(-26,.3),d_bas=(-26,.3),d_hoh=(-25,.35),d_thr=(-28,.3),d_one8=(-29,.4),
    lo=(-24.5,.3),os=(-24,.25),ho=(-24,.4),dr=(-19.5,.25),sl=(-19,.22),bo=(-25,.3),ta=(-27,.3),be=(-31,1.2)); PAN=dict(os=.15,ho=-.1,be=.15)
mix([(X[k],db,PAN.get(k,0),sd) for k,(db,sd) in DB.items()]+[(grind(X['lo'],6),-30.5,0,.25),(grind(X['os'],6),-29.5,.1,.2)],out,wet=.38,room=4.2,air=4.5)
