# va.sh escena fondo salida
R=/home/claude/repos/widget-arena; d=$(mktemp -d /tmp/wa_c_XXXX); cp $R/widget_arena.py $R/herramientas.py $R/pyi_update.py $d/ 2>/dev/null; cp -r $R/defaults $d/
cat > $d/ini.sh <<X
xfwm4 --compositor=on >/dev/null 2>&1 &
sleep 2; display -window root /tmp/cap/$2; sleep 1
python3 /tmp/cap/esc.py $d $1 $2 /tmp/cap/$3
X
timeout 100 xvfb-run -a -s "-screen 0 1920x1080x24" dbus-run-session -- bash $d/ini.sh 2>&1 | grep -v INFO | tail -${N:-8} | cut -c1-1500
