from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
import os
import re
import mimetypes


class Request:
    method = "GET"
    form = {}


request = Request()


def render_template(nombre_archivo, **contexto):
    ruta = os.path.join(os.getcwd(), "templates", nombre_archivo)

    with open(ruta, "r", encoding="utf-8") as archivo:
        html = archivo.read()

    html = re.sub(
        r"{{\s*url_for\('static',\s*filename='([^']+)'\)\s*}}",
        r"/static/\1",
        html
    )

    def bloque_not_none(match):
        variable = match.group(1)
        contenido = match.group(2)
        return contenido if contexto.get(variable) is not None else ""

    html = re.sub(
        r"{%\s*if\s+(\w+)\s+is\s+not\s+none\s*%}(.*?){%\s*endif\s*%}",
        bloque_not_none,
        html,
        flags=re.DOTALL
    )

    def bloque_normal(match):
        variable = match.group(1)
        contenido = match.group(2)
        return contenido if contexto.get(variable) else ""

    html = re.sub(
        r"{%\s*if\s+(\w+)\s*%}(.*?){%\s*endif\s*%}",
        bloque_normal,
        html,
        flags=re.DOTALL
    )

    for clave, valor in contexto.items():
        html = html.replace("{{ " + clave + " }}", str(valor))
        html = html.replace("{{" + clave + "}}", str(valor))

    return html


class Flask:
    def __init__(self, nombre):
        self.rutas = {}

    def route(self, ruta, methods=None):
        if methods is None:
            methods = ["GET"]

        def decorador(funcion):
            self.rutas[ruta] = funcion
            return funcion

        return decorador

    def run(self, debug=False, host="127.0.0.1", port=5000):
        app = self

        class Handler(BaseHTTPRequestHandler):
            def enviar(self, contenido, tipo="text/html; charset=utf-8"):
                self.send_response(200)
                self.send_header("Content-type", tipo)
                self.end_headers()
                self.wfile.write(contenido.encode("utf-8"))

            def do_GET(self):
                if self.path.startswith("/static/"):
                    ruta_archivo = os.path.join(os.getcwd(), self.path.lstrip("/"))

                    if os.path.exists(ruta_archivo):
                        tipo = mimetypes.guess_type(ruta_archivo)[0] or "text/plain"
                        self.send_response(200)
                        self.send_header("Content-type", tipo)
                        self.end_headers()

                        with open(ruta_archivo, "rb") as archivo:
                            self.wfile.write(archivo.read())
                    else:
                        self.send_error(404)

                    return

                ruta = self.path.split("?")[0]
                request.method = "GET"
                request.form = {}

                if ruta in app.rutas:
                    respuesta = app.rutas[ruta]()
                    self.enviar(respuesta)
                else:
                    self.send_error(404)

            def do_POST(self):
                largo = int(self.headers.get("Content-Length", 0))
                datos = self.rfile.read(largo).decode("utf-8")
                formulario = parse_qs(datos)

                request.method = "POST"
                request.form = {clave: valor[0] for clave, valor in formulario.items()}

                ruta = self.path.split("?")[0]

                if ruta in app.rutas:
                    respuesta = app.rutas[ruta]()
                    self.enviar(respuesta)
                else:
                    self.send_error(404)

        print(f"Servidor iniciado en http://{host}:{port}")
        HTTPServer((host, port), Handler).serve_forever()