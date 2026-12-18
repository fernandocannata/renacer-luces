"""Grupos, submasters (faders), velocidades, paletas y efectos para el baile."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_efectos_pares import CAB, PAR, dims, make, run  # noqa: E402

from luces import efectos  # noqa: E402


def perimetral(e):
    for fid in PAR[4:]:
        e.update_fixture(fid, grupo="Perimetral")
    for fid in PAR[:4]:
        e.update_fixture(fid, grupo="Trípode")


def test_grupos_por_tipo_y_propios():
    e = make()
    assert [g["name"] for g in e.groups()] == ["Cabezales", "Pares LED"] or \
        [g["name"] for g in e.groups()] == ["Pares LED", "Cabezales"]
    perimetral(e)
    names = {g["name"]: g["ids"] for g in e.groups()}
    assert names["Perimetral"] == PAR[4:] and names["Trípode"] == PAR[:4]
    e.update_fixture(PAR[0], grupo="")  # vacío: vuelve al grupo por tipo
    assert e.group_of(PAR[0]) == "Pares LED"


def test_submaster_baja_solo_su_grupo():
    e = make()
    perimetral(e)
    e.set_attrs(PAR, {"dim": 1})
    e.set_submaster("Perimetral", 0.5)
    fr = run(e, 1.5)[-1]
    d = dims(fr)
    assert d[:4] == [255] * 4
    assert all(126 <= x <= 129 for x in d[4:])


def test_flash_de_grupo():
    e = make()
    perimetral(e)
    e.set_attrs(PAR, {"dim": 0})
    e.set_hold("g:Trípode", True)
    d = dims(e.tick())
    assert d[:4] == [255] * 4 and d[4:] == [0] * 4


def test_velocidad_de_efectos_y_movimientos():
    e = make()
    a = e.add_fx(PAR, "onda", {"beats": 4})
    b = e.add_fx(CAB, "f_circulo", {"beats": 8})
    fx = {f["id"]: f for f in e.fx}
    base_a, base_b = e._fx_rate(fx[a]), e._fx_rate(fx[b])
    e.set_globals(fx_speed=2.0, mov_speed=0.5)
    assert abs(e._fx_rate(fx[a]) - 2 * base_a) < 1e-9
    assert abs(e._fx_rate(fx[b]) - 0.5 * base_b) < 1e-9
    e.set_globals(fx_speed=99)
    assert e.show["settings"]["fx_speed"] == 4.0


def test_tamano_de_movimientos_cero_los_deja_quietos():
    e = make()
    e.set_attrs(CAB, {"dim": 1})
    e.add_fx(CAB, "f_circulo", {"beats": 4, "size": 0.8})
    e.set_globals(mov_size=0.0)
    t = time.monotonic()
    pans = set()
    for k in range(20):
        e.tick(t + k * 0.05)
        pans.add(e.preview[CAB[0]]["p"])
    assert len(pans) == 1
    e.set_globals(mov_size=1.0)
    for k in range(20, 40):
        e.tick(t + k * 0.05)
        pans.add(e.preview[CAB[0]]["p"])
    assert len(pans) > 5


def test_paleta_cambia_los_efectos_de_color():
    e = make()
    f1 = e.add_fx(PAR, "color_beat", {"colors": ["#ff0000", "#00ff00"]})
    e.set_palette("hielo")
    pal = dict((k, c) for k, _, c in efectos.PALETTES)["hielo"]
    assert next(f for f in e.fx if f["id"] == f1)["colors"] == pal
    # los nuevos también la toman
    f2 = e.add_fx(PAR[:2], "confeti", {"colors": ["#ff0000"]})
    assert next(f for f in e.fx if f["id"] == f2)["colors"] == pal
    e.set_palette(None)
    assert e.show["settings"]["paleta"] is None


def test_mezclar_color_a_mano_saca_el_efecto_de_color():
    e = make()
    e.add_fx(PAR, "arcoiris")
    e.set_attrs(PAR[:2], {"r": 1.0})
    ids = [i for f in e.fx for i in f["ids"]]
    assert PAR[0] not in ids and PAR[2] in ids


def test_subida_termina_sola_y_queda_todo_prendido():
    e = make()
    e.set_bpm(120)
    e.set_attrs(PAR, {"dim": 0.4})
    e.add_fx(PAR, "subida", {"beats": 4})  # 4 tiempos a 120 = 2 segundos
    t = time.monotonic()
    for k in range(60):
        e.tick(t + k * 0.05)
    assert not e.fx
    assert all(e.look[p]["dim"] == 1.0 for p in PAR)


def test_color_al_beat_cambia_en_cada_tiempo():
    fx = {"type": "color_beat", "beats": 4, "spread": 0.0, "colors": ["#ff0000", "#00ff00", "#0000ff", "#ffffff"]}
    seen = [efectos.fx_eval(fx, 0, 4, b / 4 + 0.01, "s")[1] for b in range(4)]
    assert len({tuple(c) for c in seen}) == 4


def test_orden_de_las_filas_del_escenario():
    e = make()
    perimetral(e)
    names = lambda: [g["name"] for g in e.groups()]
    assert names() == ["Trípode", "Perimetral", "Cabezales"]  # arriba los pares, abajo los cabezales
    e.set_rows(["Trípode", "Cabezales", "Perimetral"])
    assert names() == ["Trípode", "Cabezales", "Perimetral"]
    e.update_fixture(PAR[0], grupo="Nuevo")  # un grupo nuevo va al final hasta que se acomode
    assert names()[-1] == "Nuevo"


def test_truss_y_piso_editables():
    e = make()
    perimetral(e)
    name = e.add_row("truss")
    assert name == "Truss 1" and {k: e.groups()[-1][k] for k in ("name", "ids", "tipo", "lugar")} == {"name": "Truss 1", "ids": [], "tipo": "vacio", "lugar": "truss"}
    # la perimetral al piso
    e.update_row("Perimetral", lugar="piso")
    assert next(g for g in e.groups() if g["name"] == "Perimetral")["lugar"] == "piso"
    # arrastrar el par 1 al truss nuevo, y el par 2 antes que él
    e.place_fixture(PAR[0], "Truss 1")
    e.place_fixture(PAR[1], "Truss 1", before=PAR[0])
    assert next(g for g in e.groups() if g["name"] == "Truss 1")["ids"] == [PAR[1], PAR[0]]
    # renombrar lleva los equipos y el fader
    e.set_submaster("Truss 1", 0.3)
    e.update_row("Truss 1", new_name="Frente")
    g = next(g for g in e.groups() if g["name"] == "Frente")
    assert g["ids"] == [PAR[1], PAR[0]] and e.show["settings"]["submasters"]["Frente"] == 0.3
    # una fila con equipos no se borra; vacía sí
    try:
        e.remove_row("Frente")
        assert False
    except ValueError:
        pass
    e.add_row("piso", "Vacía")
    e.remove_row("Vacía")
    assert all(g["name"] != "Vacía" for g in e.groups())


def test_transicion_de_color():
    e = make()                       # los pares arrancan en azul
    e.set_attrs(PAR, {"dim": 1})
    e.set_color_fade(2)
    t = time.monotonic()
    e.set_color(PAR, [1, 0, 0, 0])   # a rojo, en 2 segundos
    a = 48 + 1                       # canal de rojo del par 1
    mid = e.tick(t + 1.0)
    assert 60 < mid[a] < 200 and 60 < mid[a + 2] < 200   # a mitad de camino: algo de rojo y algo de azul
    end = e.tick(t + 2.2)
    assert end[a] == 255 and end[a + 2] == 0
    # de golpe
    e.set_color_fade(0)
    e.set_color(PAR, [0, 1, 0, 0])
    fr = e.tick(time.monotonic())
    assert fr[a + 1] == 255 and fr[a] == 0
    # un fader (mezcla a mano) corta la transición de ese color
    e.set_color_fade(4)
    e.set_color(PAR, [1, 0, 0, 0])
    e.set_attrs(PAR, {"g": 0.0})
    fr = e.tick(time.monotonic() + 0.1)
    assert fr[a + 1] == 0


def test_grupos_propios_con_la_seleccion():
    e = make()
    gid = e.create_group([PAR[0], PAR[3], PAR[4]])
    g = e.custom_groups()[0]
    assert g["name"] == "Grupo 1" and g["ids"] == [PAR[0], PAR[3], PAR[4]] and g["color"]
    # su fader baja solo esos
    e.set_attrs(PAR, {"dim": 1})
    e.set_submaster("c:" + gid, 0.0)
    d = dims(run(e, 1.5)[-1])
    assert d[0] == 0 and d[3] == 0 and d[4] == 0 and d[1] == 255
    # flash del grupo
    e.set_hold("gc:" + gid, True)
    assert dims(e.tick())[0] == 255
    e.set_hold("gc:" + gid, False)
    e.update_group(gid, name="Puntas", ids=[PAR[0], PAR[7]])
    assert e.custom_groups()[0]["name"] == "Puntas" and e.custom_groups()[0]["ids"] == [PAR[0], PAR[7]]
    e.remove_fixture(PAR[7])
    assert e.custom_groups()[0]["ids"] == [PAR[0]]
    e.delete_group(gid)
    assert e.custom_groups() == [] and "c:" + gid not in e.show["settings"]["submasters"]


def test_blind_programa_sin_que_lo_vea_el_publico():
    e = make()                         # pares en azul
    e.set_attrs(PAR, {"dim": 1})
    a = 48 + 1                         # canal de rojo del par 1
    e.tick()
    e.blind_on()
    e.set_color(PAR[:2], [1, 0, 0, 0])  # se programa rojo en blind
    e.add_fx(PAR[:2], "pulso")
    fr = e.tick()
    assert fr[a] == 0 and fr[a + 2] == 255          # el público sigue viendo azul
    assert e.preview[PAR[0]]["c"].lower().startswith("#ff")   # el dibujo muestra lo programado
    e.set_blind_mix(0.5)
    fr = e.tick()
    assert 100 < fr[a] < 160                          # a mitad del fader, mitad y mitad
    e.set_blind_mix(1.0)
    e.tick()
    assert e.blind is None                            # arriba de todo: ya está en vivo
    assert e.look[PAR[0]]["r"] == 1 and any(f["type"] == "pulso" for f in e.fx)


def test_blind_descartar_y_pase_automatico():
    e = make()
    e.set_attrs(PAR, {"dim": 1})
    e.blind_on()
    e.set_color(PAR, [1, 0, 0, 0])
    e.blind_cancel()
    assert e.blind is None and e.look[PAR[0]]["b"] == 1 and e.look[PAR[0]]["r"] == 0
    e.blind_on()
    e.set_color(PAR, [1, 0, 0, 0])
    e.blind_go(1.0)
    t = time.monotonic()
    e.tick(t + 0.5)
    assert e.blind is not None and 0.3 < e.blind_mix < 0.7
    e.tick(t + 1.2)
    assert e.blind is None and e.tick(t + 1.3)[49] == 255


def test_transicion_no_se_nota_al_subir_el_fader():
    e = make()                      # azules
    e.set_attrs(PAR, {"dim": 0})
    e.set_color_fade(5)
    e.set_color(PAR, [1, 0, 0, 0])  # apagados: el color cambia de una
    assert not e.cfades
    e.set_attrs(PAR, {"dim": 0.6})  # el fader de intensidad es inmediato y ya en rojo
    fr = e.tick(time.monotonic() + 0.05)
    assert fr[48] == 153 and fr[49] == 255 and fr[51] == 0


def test_equipos_arriba_del_truss():
    e = make()
    ids = CAB + PAR
    row = e.group_of(CAB[0])
    e.place_fixture(ids[-1], row, montaje="arriba")
    f = e.fixture(ids[-1])
    assert f["montaje"] == "arriba" and e.group_of(f["id"]) == row
    e.place_fixture(ids[-1], row, montaje="colgado")
    assert "montaje" not in e.fixture(ids[-1])
    e.place_fixture(ids[-1], row, montaje="arriba")
    e.place_fixture(ids[-1], row)  # sin montaje: lo deja como estaba
    assert e.fixture(ids[-1])["montaje"] == "arriba"
    assert ids[-1] in next(g["ids"] for g in e.groups() if g["name"] == row)


def test_puestos_del_truss():
    e = make()
    e.add_row("truss", "Dúo")
    a, b = CAB[:2]
    for fid in (a, b):
        e.place_fixture(fid, "Dúo")
    for fid in PAR[:4]:
        e.place_fixture(fid, "Dúo", montaje="arriba")
    g = next(x for x in e.groups() if x["name"] == "Dúo")
    # parejos: 2 abajo a 25% y 75%, 4 arriba a 12.5 / 37.5 / 62.5 / 87.5
    assert [g["pos"][i] for i in (a, b)] == [25, 75]
    assert [g["pos"][i] for i in PAR[:4]] == [12.5, 37.5, 62.5, 87.5]
    # uno en cada punta: puesto 1 y 4 de 4
    e.set_puesto(b, "Dúo", 3)
    e.set_puesto(a, "Dúo", 0)
    g = next(x for x in e.groups() if x["name"] == "Dúo")
    assert g["pos"][a] == 12.5 and g["pos"][b] == 87.5
    # a un puesto ocupado: se intercambian, y la lista queda de izquierda a derecha
    e.set_puesto(a, "Dúo", 3)
    g = next(x for x in e.groups() if x["name"] == "Dúo")
    assert g["pos"][a] == 87.5 and g["pos"][b] == 12.5
    assert [i for i in g["ids"] if i in (a, b)] == [b, a]
    # los de arriba no se movieron
    assert [g["pos"][i] for i in PAR[:4]] == [12.5, 37.5, 62.5, 87.5]
    # más puestos y volver a parejos
    e.update_row("Dúo", puestos=6)
    assert next(x for x in e.groups() if x["name"] == "Dúo")["slots"]["colgado"] == 6
    e.even_row("Dúo")
    g = next(x for x in e.groups() if x["name"] == "Dúo")
    assert sorted(g["pos"][i] for i in (a, b)) == [25, 75]


def test_strobo_en_cascada():
    e = make()
    e.set_cascada(quienes="pares", sync=False, hz=10, orden="izq", destellos=1, cola=1)
    steps = e.cascada_steps()
    assert [s[0] for s in steps] == [f for f in PAR if any(f in s for s in steps)] and len(steps) == 8
    e.set_hold("cascada", True)
    lit_seq = []
    for f in run(e, 1.6, 0.01):
        lit = [i for i, d in enumerate(dims(f)) if d > 0]
        assert len(lit) <= 1                  # de a uno, el resto a negro
        if lit and (not lit_seq or lit_seq[-1] != lit[0]):
            lit_seq.append(lit[0])
    assert lit_seq[:8] == list(range(8)), lit_seq   # en secuencia, de izquierda a derecha
    e.set_hold("cascada", False)
    assert e.casc_pos == 0 or run(e, 0.1) and e.casc_pos == 0
    # ida y vuelta, del centro, por filas y al azar arman pasos válidos
    for o in ("ida", "centro", "afuera", "filas", "azar", "der"):
        e.set_cascada(orden=o)
        steps = e.cascada_steps()
        assert steps and set(sum(steps, [])) == set(PAR)
    e.set_cascada(orden="nada", div=3, destellos=9)
    st = e.show["settings"]["cascada"]
    assert st["orden"] == "der" and st["div"] in (2, 4) and st["destellos"] == 3


def test_guardar_equipos_y_montajes():
    e = make()
    perimetral(e)
    e.set_attrs(PAR, {"dim": 1})
    base = e.save_montaje("Salón grande")
    # evento chico: sin los perimetrales y sin 2 cabezales
    e.store_fixtures(PAR[4:] + CAB[2:])
    names = {g["name"]: g["ids"] for g in e.groups()}
    assert "Perimetral" not in names or not names["Perimetral"]
    assert all(i not in sum(names.values(), []) for i in PAR[4:] + CAB[2:])
    assert set(e.movers()) == set(CAB[:2])
    f = run(e, 0.1)[-1]
    assert dims(f)[4:] == [0, 0, 0, 0] and dims(f)[0] > 0   # los guardados no mandan nada
    # un guardado puede compartir dirección con uno montado sin marcar conflicto
    e.update_fixture(PAR[5], address=e.fixture(PAR[0])["address"])
    assert e.conflicts() == []
    e.update_fixture(PAR[5], address=e.fixture(PAR[4])["address"] + 8)
    chico = e.save_montaje("Salón chico")
    assert [m["name"] for m in e.montajes()] == ["Salón grande", "Salón chico"]
    assert next(m for m in e.montajes() if m["id"] == chico)["count"] == len(CAB + PAR) - 6
    e.load_montaje(base)
    assert set(e.movers()) == set(CAB)
    assert next(g for g in e.groups() if g["name"] == "Perimetral")["ids"] == PAR[4:]
    e.load_montaje(chico)
    assert set(e.movers()) == set(CAB[:2])
    # arrastrarlo a una fila lo vuelve a montar
    e.place_fixture(CAB[3], e.group_of(CAB[0]))
    assert CAB[3] in e.movers()
    e.store_fixtures([CAB[3]], on=True)
    e.store_fixtures([CAB[3]], on=False)
    assert CAB[3] in e.movers()
    e.delete_montaje(base)
    assert [m["name"] for m in e.montajes()] == ["Salón chico"]
