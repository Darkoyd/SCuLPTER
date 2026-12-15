class Nodo:
    def __init__(self, nombre, funcion=None, entradas=()):
        self.nombre = nombre
        self.funcion = funcion
        self.entradas = list(entradas)
        self.valor = None
        self.version = 0


class Grafo:
    def __init__(self):
        self.nodos = []
        self.al_cambiar = {}

    def fuente(self, nombre):
        nodo = Nodo(nombre)
        self.nodos.append(nodo)
        return nodo

    def derivado(self, nombre, funcion, entradas):
        nodo = Nodo(nombre, funcion, entradas)
        self.nodos.append(nodo)
        return nodo

    def escuchar(self, nodo, funcion):
        self.al_cambiar[nodo] = funcion

    def propagar(self, cambios):
        cambiados = set()
        for fuente, valor in cambios.items():
            self._asignar(fuente, valor, cambiados)
        for nodo in self.nodos:
            if nodo.funcion is None:
                continue
            valores = []
            tocado = False
            for entrada in nodo.entradas:
                valores.append(entrada.valor)
                if entrada in cambiados:
                    tocado = True
            if not tocado:
                continue
            nuevo = nodo.funcion(valores)
            if nuevo != nodo.valor:
                self._asignar(nodo, nuevo, cambiados)

    def _asignar(self, nodo, valor, cambiados):
        nodo.valor = valor
        nodo.version += 1
        cambiados.add(nodo)
        if nodo in self.al_cambiar:
            self.al_cambiar[nodo](valor, nodo.version)


class Estable:
    def __init__(self, veces=3):
        self.veces = veces
        self.candidato = None
        self.repeticiones = 0
        self.actual = None

    def __call__(self, entradas):
        votado = entradas[0]
        if votado is None:
            return self.actual
        _, programa = votado
        if programa == self.candidato:
            self.repeticiones += 1
        else:
            self.candidato = programa
            self.repeticiones = 1
        if self.repeticiones >= self.veces:
            self.actual = programa
        return self.actual
