# t278.py
# [PACK278] El arbol avisa una sola vez a la tienda de que esta puesto; sin internet, otro dia.
import sys, os
D = sys.argv[1]
exec(open(D + '/head.py').read())


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


pide, falla = [], [True]
def get(u, lim):
    pide.append(u)
    if falla[0]:
        raise OSError('sin red')
    return b'ok'
bueno = wa._tienda_get; wa._tienda_get = get
ok(wa.regalo_avisar(espera=True) is None and not pide, 'en las pruebas (WA_OFFLINE) no avisa')
for k in ('WA_OFFLINE', 'CI'): os.environ.pop(k, None)
wa.regalo_avisar(espera=True); ok(len(pide) == 1 and pide[0].startswith('https://valivan.shop/arbol?instalado='), 'avisa: ' + pide[0])
falla[0] = False; wa.regalo_avisar(espera=True); ok(len(pide) == 2, 'fallo: se prueba otra vez')
ok(wa.regalo_avisar(espera=True) is None and len(pide) == 2, 'ya avisado: nunca mas')
print('FIN OK'); sys.stdout.flush(); os._exit(0)
