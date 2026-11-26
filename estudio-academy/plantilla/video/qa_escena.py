"""QA mecánico de composiciones Academy (cuesta ~0 tokens). Cubre los «defectos duros» que antes buscaba un revisor LLM.
Uso: python qa_escena.py [compositions/sNN.html ...]   (sin argumentos: todas las de compositions/)
Sale con código 1 si hay fallos. Lo que no se puede medir en texto (fidelidad de la interfaz, metáfora visual,
solapes reales) sigue siendo cosa de la hoja de fotogramas."""
import re, sys, glob, os

def fallos(path):
    t = open(path, encoding="utf8").read()
    f = []; av = []
    # marca
    if re.search(r"One Screen", t): f.append("«One Screen» partido (debe ser OneScreen)")
    if re.search(r"odoo|odú", t, re.I): f.append("menciona Odoo (prohibido al cliente)")
    # neón / sombras
    for m in re.finditer(r"box-shadow\s*:\s*([^;\"}]+)", t, re.I):
        v = m.group(1)
        for blur in re.findall(r"-?\d+(?:\.\d+)?px\s+-?\d+(?:\.\d+)?px\s+(\d+(?:\.\d+)?)px", v):
            if float(blur) >= 40: f.append(f"sombra de {blur}px: {v.strip()[:60]}")
        for c in re.findall(r"rgba?\(([^)]*)\)", v):
            n = [float(x) for x in re.findall(r"[\d.]+", c)[:3]]
            if len(n) == 3 and max(n) > 40 and not (max(n) - min(n) < 12): f.append(f"sombra de color: {v.strip()[:60]}")
    if re.search(r"drop-shadow\([^)]*(\d{2,})px", t) and any(int(x) >= 30 for x in re.findall(r"drop-shadow\([^)]*?(\d{2,})px", t)):
        f.append("drop-shadow >= 30px")
    # determinismo
    if "Math.random" in t: f.append("Math.random (usar AC.seeded)")
    if re.search(r"repeat\s*:\s*-1", t): f.append("repeat:-1")
    if re.search(r"tl\.set\([^)]*visibility\s*:\s*[\"']visible", t): f.append("tl.set visibility visible (fuga entre escenas)")
    if "pathLength" in t and "getTotalLength" not in t: av.append("pathLength sin getTotalLength (verificar el trazo en la hoja)")
    # tiempos a mano: números fijos como posición en tl.* fuera de AC.*
    for m in re.finditer(r"tl\.(?:to|from|fromTo|set)\([^\n]*?,\s*(\d+\.\d+|\d+)\s*\)\s*;", t):
        seg = m.group(0)
        if "AC." not in seg and not re.search(r"<\s*0?\.?\d", seg):
            av.append("posible tiempo escrito a mano: " + seg[-70:]); break
    # fuentes y estructura
    if "<template" not in t: f.append("sin <template> (sub-composición)")
    if "window.__timelines" not in t: f.append("sin window.__timelines")
    if "@font-face" not in t: f.append("sin @font-face (python arreglar_fuentes.py)")
    if "backdrop-filter" in t and "blur(34px)" not in t: f.append("vidrio sin blur(34px)")
    return f, av

if __name__ == "__main__":
    ar = sys.argv[1:] or sorted(glob.glob("compositions/*.html"))
    mal = 0
    for p in ar:
        r, av = fallos(p)
        print(("OK   " if not r else "FALLA"), os.path.basename(p))
        for x in r: print("      -", x)
        for x in av: print("      ? aviso:", x)
        mal += bool(r)
    sys.exit(1 if mal else 0)
