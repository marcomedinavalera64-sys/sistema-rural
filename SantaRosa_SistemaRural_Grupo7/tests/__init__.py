"""Pruebas: conectan el exportador PDF real al puerto del dominio."""
from dominio.puertos import configurar_exportador
from infraestructura.exportador import ExportadorPDF

configurar_exportador(ExportadorPDF())
