"""Punto de entrada: conecta las capas y abre la interfaz."""
import tkinter as tk

from aplicacion.sistema import Sistema
from dominio.puertos import configurar_exportador
from infraestructura.exportador import ExportadorPDF
from presentacion.interfaz import Aplicacion

if __name__ == "__main__":
    configurar_exportador(ExportadorPDF())
    ventana = tk.Tk()
    app = Aplicacion(ventana, Sistema())
    ventana.mainloop()
