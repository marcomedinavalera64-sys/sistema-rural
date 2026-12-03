"""Exportador de reportes a PDF (sin dependencias externas)."""
from __future__ import annotations

from datetime import datetime

from dominio.puertos import Exportador


def _escapar_pdf(texto: str) -> str:
    """Escapa paréntesis y barras invertidas, obligatorio dentro de un string PDF."""
    return texto.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def _normalizar_filas(datos: list[dict] | dict) -> list[str]:
    """Convierte lo que devuelve Reporte.generar() en líneas de texto."""
    lineas: list[str] = []
    if isinstance(datos, dict):
        for clave, valor in datos.items():
            lineas.append(f"{clave}: {valor}")
    elif isinstance(datos, list):
        for i, fila in enumerate(datos, start=1):
            if isinstance(fila, dict):
                resumen = "  |  ".join(f"{k}: {v}" for k, v in fila.items())
                lineas.append(f"{i}. {resumen}")
            else:
                lineas.append(f"{i}. {fila}")
    else:
        lineas.append(str(datos))
    return lineas


ANCHO, ALTO = 595, 842  # tamaño A4 en puntos
MARGEN_IZQ, Y_INICIAL, INTERLINEADO = 50, ALTO - 70, 16
LINEAS_POR_PAGINA = (Y_INICIAL - 50) // INTERLINEADO


def _paginar(titulo: str, lineas_datos: list[str]) -> list[list[str]]:
    """Reparte las líneas en páginas; la primera lleva el título y la fecha."""
    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
    paginas: list[list[str]] = []
    bloque = [f"Reporte: {titulo}", f"Generado: {fecha}", ""]
    for linea in lineas_datos:
        if len(bloque) >= LINEAS_POR_PAGINA:
            paginas.append(bloque)
            bloque = []
        bloque.append(linea)
    paginas.append(bloque)
    if not lineas_datos:
        paginas[-1].append("(sin datos para mostrar)")
    return paginas


def _flujo_pagina(pagina: list[str]) -> bytes:
    """Convierte las líneas de una página en el flujo de texto del PDF."""
    flujo = []
    y = Y_INICIAL
    for i, linea in enumerate(pagina):
        tamano = 14 if i == 0 else 10
        flujo.append(f"BT /F1 {tamano} Tf {MARGEN_IZQ} {y} Td ({_escapar_pdf(linea)}) Tj ET")
        y -= INTERLINEADO
    return "\n".join(flujo).encode("latin-1", errors="replace")


def _construir_objetos(paginas: list[list[str]]) -> list[bytes]:
    """Arma los objetos PDF ."""
    objetos: list[bytes] = []

    def nuevo_objeto(contenido: bytes) -> int:
        objetos.append(contenido)
        return len(objetos)

    id_catalogo = nuevo_objeto(b"")  # se completa al final (necesita conocer Pages)
    id_pages = nuevo_objeto(b"")
    id_fuente = nuevo_objeto(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
    )
    ids_paginas: list[int] = []
    for pagina in paginas:
        contenido = _flujo_pagina(pagina)
        id_contenido = nuevo_objeto(
            b"<< /Length " + str(len(contenido)).encode() + b" >>\nstream\n"
            + contenido + b"\nendstream"
        )
        id_pagina = nuevo_objeto(
            (
                f"<< /Type /Page /Parent {id_pages} 0 R /Resources "
                f"<< /Font << /F1 {id_fuente} 0 R >> >> /MediaBox [0 0 {ANCHO} {ALTO}] "
                f"/Contents {id_contenido} 0 R >>"
            ).encode("latin-1")
        )
        ids_paginas.append(id_pagina)

    kids = " ".join(f"{pid} 0 R" for pid in ids_paginas)
    objetos[id_pages - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(ids_paginas)} >>".encode("latin-1")
    objetos[id_catalogo - 1] = f"<< /Type /Catalog /Pages {id_pages} 0 R >>".encode("latin-1")
    return objetos


def _ensamblar_pdf(objetos: list[bytes]) -> bytes:
    """Escribe el archivo final con encabezado, tabla xref válida y trailer."""
    salida = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objetos, start=1):
        offsets.append(len(salida))
        salida += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"

    inicio_xref = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n".encode()
    salida += b"0000000000 65535 f \n"
    for offset in offsets:
        salida += f"{offset:010d} 00000 n \n".encode()
    salida += (
        f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\n"
        f"startxref\n{inicio_xref}\n%%EOF"
    ).encode()
    return bytes(salida)


def exportar_pdf(titulo: str, datos: list[dict] | dict, ruta: str) -> str:
    """Genera un PDF (varias páginas si hay muchas filas) con el título y los datos del reporte."""
    paginas = _paginar(titulo, _normalizar_filas(datos))
    contenido = _ensamblar_pdf(_construir_objetos(paginas))
    if not ruta.lower().endswith(".pdf"):
        ruta += ".pdf"
    with open(ruta, "wb") as archivo:
        archivo.write(contenido)
    return ruta


class ExportadorPDF(Exportador):
    """Implementación concreta del puerto de exportación: genera PDF."""

    def exportar(self, titulo: str, datos: list[dict] | dict, ruta: str) -> str:
        return exportar_pdf(titulo, datos, ruta)
