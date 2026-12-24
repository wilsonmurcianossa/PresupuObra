#!/usr/bin/env python
# -*- coding: utf-8 -*-
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

LINEA = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) \| (.*)$")
OK = re.compile(r"^OK \| Base=(.*?) \| Archivo=(.*?) \| TamanoMB=([\d.,]+) \| EntradasTOC=(\d+)$")
ERROR = re.compile(r"^ERROR \| Base=(.*?) \| (.*)$")


def leer_ultima_ejecucion(log_path):
    lines = log_path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    start = None
    for i in range(len(lines) - 1, -1, -1):
        m = LINEA.match(lines[i])
        if m and m.group(2).startswith("INICIO | Tipo="):
            start = i
            break
    if start is None:
        raise ValueError("No se encontro una ejecucion INICIO en el log.")

    m = LINEA.match(lines[start])
    data = {
        "sistema": "PresupuObra",
        "tipo_backup": m.group(2).split("Tipo=", 1)[1].strip(),
        "fecha_inicio": m.group(1),
        "fecha_fin": None,
        "estado": "EN_PROCESO",
        "bases": [],
        "errores": [],
        "archivo_log": str(log_path.resolve()),
    }

    for line in lines[start + 1:]:
        m = LINEA.match(line)
        if not m:
            continue
        msg = m.group(2)
        item = OK.match(msg)
        if item:
            data["bases"].append({
                "base_datos": item.group(1),
                "archivo": item.group(2),
                "tamano_mb": float(item.group(3).replace(",", ".")),
                "entradas_toc": int(item.group(4)),
                "estado": "OK",
            })
            continue
        item = ERROR.match(msg)
        if item:
            data["errores"].append({"base_datos": item.group(1), "mensaje": item.group(2)})
            continue
        if msg.startswith("FIN OK"):
            data["estado"] = "OK"
            data["fecha_fin"] = m.group(1)
            break
        if msg.startswith("FIN CON ERRORES"):
            data["estado"] = "ERROR"
            data["fecha_fin"] = m.group(1)
            data["detalle_final"] = msg
            break
        if msg.startswith("ERROR GENERAL"):
            data["estado"] = "ERROR"
            data["fecha_fin"] = m.group(1)
            data["errores"].append({"base_datos": "GENERAL", "mensaje": msg})
            break

    if data["estado"] == "EN_PROCESO":
        data["detalle_final"] = "No se encontro una linea de finalizacion."
    data["bases_correctas"] = len(data["bases"])
    data["bases_con_error"] = len(data["errores"])
    data["total_bases"] = data["bases_correctas"] + data["bases_con_error"]
    data["tamano_total_mb"] = round(sum(x["tamano_mb"] for x in data["bases"]), 2)
    return data


def crear_pdf(data, destination):
    doc = SimpleDocTemplate(
        str(destination), pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
        topMargin=18*mm, bottomMargin=18*mm,
        title="Informe de respaldo PresupuObra", author="PresupuObra"
    )
    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "POtitle", parent=styles["Title"], alignment=TA_CENTER,
        textColor=colors.HexColor("#17365D"), fontSize=17, leading=21
    )
    heading = ParagraphStyle(
        "POheading", parent=styles["Heading2"],
        textColor=colors.HexColor("#17365D"), spaceBefore=10, spaceAfter=7
    )
    story = [
        Paragraph("PresupuObra", title),
        Paragraph("Informe de ejecucion de copia de seguridad", heading),
        Spacer(1, 4*mm),
    ]
    rows = [
        ["Campo", "Resultado"],
        ["Tipo de respaldo", data["tipo_backup"]],
        ["Inicio", data["fecha_inicio"]],
        ["Finalizacion", data["fecha_fin"] or "No registrada"],
        ["Estado", data["estado"]],
        ["Bases correctas", str(data["bases_correctas"])],
        ["Bases con error", str(data["bases_con_error"])],
        ["Tamano total (MB)", str(data["tamano_total_mb"])],
    ]
    table = Table(rows, colWidths=[65*mm, 98*mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("GRID", (0,0), (-1,-1), .4, colors.HexColor("#B7C9D6")),
        ("BACKGROUND", (0,1), (-1,-1), colors.HexColor("#F4F7FA")),
        ("FONTNAME", (0,1), (0,-1), "Helvetica-Bold"),
        ("FONTSIZE", (0,0), (-1,-1), 9),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING", (0,0), (-1,-1), 7),
        ("RIGHTPADDING", (0,0), (-1,-1), 7),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
    ]))
    story.extend([table, Paragraph("Detalle de bases de datos", heading)])
    detail = [["Base de datos", "Estado", "MB", "TOC", "Archivo"]]
    for b in data["bases"]:
        detail.append([b["base_datos"], b["estado"], f'{b["tamano_mb"]:.2f}',
                       str(b["entradas_toc"]), b["archivo"]])
    if len(detail) == 1:
        detail.append(["Sin respaldos correctos", "-", "-", "-", "-"])
    table2 = Table(detail, colWidths=[32*mm, 18*mm, 15*mm, 15*mm, 88*mm], repeatRows=1)
    table2.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#D9EAF7")),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#B7C9D6")),
        ("FONTSIZE", (0,0), (-1,-1), 7),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING", (0,0), (-1,-1), 4),
        ("RIGHTPADDING", (0,0), (-1,-1), 4),
        ("TOPPADDING", (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
    ]))
    story.append(table2)
    if data["errores"]:
        story.append(Paragraph("Errores registrados", heading))
        for e in data["errores"]:
            story.append(Paragraph(f'<b>{e["base_datos"]}:</b> {e["mensaje"]}', styles["BodyText"]))
            story.append(Spacer(1, 2*mm))
    story.extend([
        Spacer(1, 8*mm),
        Paragraph(
            "La verificacion registrada confirma que el archivo fue generado y que "
            "su listado TOC pudo leerse mediante pg_restore -l. Este informe no "
            "sustituye una prueba de restauracion completa.",
            styles["Italic"]
        )
    ])
    doc.build(story)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", required=True)
    parser.add_argument("--salida", required=True)
    args = parser.parse_args()
    log_path = Path(args.log)
    output = Path(args.salida)
    if not log_path.is_file():
        print(f"ERROR: No existe el log: {log_path}", file=sys.stderr)
        return 2
    output.mkdir(parents=True, exist_ok=True)
    data = leer_ultima_ejecucion(log_path)
    stamp = datetime.strptime(data["fecha_inicio"], "%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%d_%H%M%S")
    name = f'informe_backup_{data["tipo_backup"]}_{stamp}'
    json_path = output / f"{name}.json"
    pdf_path = output / f"{name}.pdf"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    crear_pdf(data, pdf_path)
    print(f"JSON generado: {json_path}")
    print(f"PDF generado: {pdf_path}")
    print(f"Estado: {data['estado']}")
    return 0 if data["estado"] == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
