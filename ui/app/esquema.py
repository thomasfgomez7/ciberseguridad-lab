"""Esquema de progreso.yaml y de docs/bibliografia.yaml.

Es la única definición del esquema: la usan la web (lectura y escritura), el validador
(scripts/validar-progreso.py) y el generador de PROGRESO.md. La documentación para
personas está en docs/esquema-progreso.md: si cambiás algo acá, actualizala.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

CAPITULO_MAX = 24

Fase = Literal["entorno", "diagnostico", "objetivos", "teoria", "evaluacion",
               "laboratorio", "desafio", "cierre"]
FASES_CAP0: tuple[str, ...] = ("entorno", "diagnostico")
FASES: tuple[str, ...] = ("objetivos", "teoria", "evaluacion", "laboratorio", "desafio", "cierre")
NOMBRES_FASE = {
    "entorno": "Entorno de laboratorio",
    "diagnostico": "Examen diagnóstico",
    "objetivos": "Objetivos y mapa",
    "teoria": "Teoría",
    "evaluacion": "Evaluación teórica",
    "laboratorio": "Laboratorio guiado",
    "desafio": "Desafío práctico",
    "cierre": "Cierre",
}

EstadoCapitulo = Literal["pendiente", "en_curso", "aprobado"]
EstadoLectura = Literal["pendiente", "leyendo", "leido"]
ESTADOS_LECTURA: tuple[str, ...] = ("pendiente", "leyendo", "leido")

NOTAS_MAX = 4000
APROBACION = 80.0


class Modelo(BaseModel):
    # extra="forbid": un campo mal escrito ("solucion_desbloqeada") es un error, no un
    # dato que se ignora en silencio.
    model_config = ConfigDict(extra="forbid")


# --- progreso.yaml ------------------------------------------------------------------

class Evaluacion(Modelo):
    fecha: date
    tipo: Literal["diagnostico", "teorica", "quiz", "repaso", "entrevista", "desafio"]
    estado: Literal["en_curso", "corregida"] = "corregida"
    puntaje: float | None = Field(default=None, ge=0)
    total: float | None = Field(default=None, gt=0)
    preguntas_falladas: list[str] = []
    archivo: str | None = None
    notas: str = ""

    @model_validator(mode="after")
    def _puntaje(self):
        if self.estado == "corregida":
            if self.puntaje is None or self.total is None:
                raise ValueError("una evaluación corregida necesita puntaje y total")
            if self.puntaje > self.total:
                raise ValueError("el puntaje no puede superar el total")
        if self.archivo and (self.archivo.startswith("/") or ".." in self.archivo.split("/")):
            raise ValueError("archivo debe ser una ruta relativa a la raíz del repo")
        return self

    @property
    def porcentaje(self) -> float | None:
        if self.puntaje is None or not self.total:
            return None
        return round(100 * self.puntaje / self.total, 1)

    @property
    def aprobada(self) -> bool | None:
        """None si no aplica: el diagnóstico no se aprueba ni se desaprueba."""
        if self.estado != "corregida" or self.tipo in ("diagnostico", "repaso", "entrevista"):
            return None
        return self.porcentaje >= APROBACION


class Lab(Modelo):
    estado: Literal["sin_crear", "creado", "verificado", "verificacion_fallida"] = "sin_crear"
    fecha_verificacion: date | None = None


class Desafio(Modelo):
    estado: Literal["pendiente", "en_curso", "resuelto", "resuelto_con_solucion"] = "pendiente"
    fecha: date | None = None


class Capitulo(Modelo):
    estado: EstadoCapitulo = "pendiente"
    fases_completadas: list[Fase] = []
    fast_track: bool = False
    fecha_aprobacion: date | None = None
    evaluaciones: list[Evaluacion] = []
    lab: Lab = Lab()
    desafio: Desafio = Desafio()
    solucion_desbloqueada: bool = False
    notas: str = ""


class Actual(Modelo):
    capitulo: int = Field(ge=0, le=CAPITULO_MAX)
    fase: Fase
    detalle: str = ""


class ConceptoDebil(Modelo):
    concepto: str = Field(min_length=1)
    capitulo: int = Field(ge=0, le=CAPITULO_MAX)
    detectado: date
    ultimo_repaso: date | None = None
    estado: Literal["en_repaso", "superado"] = "en_repaso"
    repasos_correctos: int = Field(default=0, ge=0)


class TemaConsultado(Modelo):
    fecha: date
    tema: str = Field(min_length=1)
    capitulo_relacionado: int | None = Field(default=None, ge=0, le=CAPITULO_MAX)
    notas: str = ""


class Lectura(Modelo):
    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    estado: EstadoLectura = "pendiente"
    notas: str = Field(default="", max_length=NOTAS_MAX)
    actualizado: date | None = None


class ComponenteEntorno(Modelo):
    componente: str
    estado: Literal["ok", "pendiente", "error"]
    nota: str = ""


class Entorno(Modelo):
    verificado: date | None = None
    notas: str = ""
    componentes: list[ComponenteEntorno] = []


class CambioRepo(Modelo):
    fecha: date
    cambio: str


class Sesion(Modelo):
    numero: int = Field(ge=1)
    inicio: date
    fin: date | None = None
    resumen: str


class Progreso(Modelo):
    version: Literal[1]
    actual: Actual
    capitulos: dict[int, Capitulo] = {}
    conceptos_debiles: list[ConceptoDebil] = []
    temas_consultados: list[TemaConsultado] = []
    lecturas: list[Lectura] = []
    proximos_pasos: list[str] = []
    entorno: Entorno = Entorno()
    repositorio: list[CambioRepo] = []
    sesiones: list[Sesion] = []

    @field_validator("capitulos")
    @classmethod
    def _claves(cls, v):
        fuera = [k for k in v if not 0 <= k <= CAPITULO_MAX]
        if fuera:
            raise ValueError(f"capítulos fuera de rango 0..{CAPITULO_MAX}: {fuera}")
        return v

    @model_validator(mode="after")
    def _coherencia(self):
        errores = []
        for num, cap in self.capitulos.items():
            validas = FASES_CAP0 if num == 0 else FASES
            malas = [f for f in cap.fases_completadas if f not in validas]
            if malas:
                errores.append(f"capítulo {num}: fases que no le corresponden: {malas}")
            if cap.estado == "aprobado":
                # Criterio de aprobación de CLAUDE.md. El cap. 0 no tiene evaluación teórica.
                if num != 0:
                    if not any(e.tipo == "teorica" and e.aprobada for e in cap.evaluaciones):
                        errores.append(f"capítulo {num}: aprobado sin evaluación teórica ≥ {APROBACION:g} %")
                    if cap.lab.estado != "verificado":
                        errores.append(f"capítulo {num}: aprobado sin el lab verificado")
                    if cap.desafio.estado != "resuelto":
                        errores.append(f"capítulo {num}: aprobado sin el desafío resuelto sin ayuda")
                if not cap.fecha_aprobacion:
                    errores.append(f"capítulo {num}: aprobado sin fecha_aprobacion")
        fase_validas = FASES_CAP0 if self.actual.capitulo == 0 else FASES
        if self.actual.fase not in fase_validas:
            errores.append(f"actual: la fase '{self.actual.fase}' no corresponde al capítulo {self.actual.capitulo}")
        actual = self.capitulos.get(self.actual.capitulo)
        if actual and actual.estado == "pendiente":
            errores.append(f"actual: el capítulo {self.actual.capitulo} figura como pendiente")
        ids = [l.id for l in self.lecturas]
        repetidos = sorted({i for i in ids if ids.count(i) > 1})
        if repetidos:
            errores.append(f"lecturas repetidas: {repetidos}")
        if errores:
            raise ValueError("; ".join(errores))
        return self

    def capitulo(self, num: int) -> Capitulo:
        """El capítulo, o uno vacío si todavía no figura en el YAML."""
        return self.capitulos.get(num) or Capitulo()

    def lectura(self, id_obra: str) -> Lectura | None:
        return next((l for l in self.lecturas if l.id == id_obra), None)


# --- docs/bibliografia.yaml -----------------------------------------------------------

TIPOS_OBRA = {
    "libro": "Libro", "documental": "Documental", "rfc": "RFC",
    "estandar": "Estándar", "paper": "Paper", "sitio": "Sitio",
}
CATEGORIAS = {
    "historia-computacion": "Historia de la computación",
    "historia-internet": "Historia de internet y las redes",
    "historia-seguridad": "Historia de la seguridad y la criptografía",
    "redes": "Redes",
    "seguridad-redes": "Seguridad de redes y detección",
    "fundamentos": "Fundamentos y diseño de seguridad",
    "criptografia": "Criptografía",
    "identidad": "Identidad y acceso",
    "ofensiva": "Ofensiva y aplicaciones",
    "contenedores": "Contenedores y Kubernetes",
    "defensa": "Defensa, monitoreo y respuesta",
    "devsecops": "DevSecOps y cadena de suministro",
    "gobierno": "Gobierno, riesgo y cumplimiento",
}
HISTORICAS = {"historia-computacion", "historia-internet", "historia-seguridad"}


class Obra(Modelo):
    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    titulo: str = Field(min_length=1)
    autores: list[str] = []
    anio: int | None = Field(default=None, ge=1800, le=2100)
    tipo: Literal["libro", "documental", "rfc", "estandar", "paper", "sitio"]
    categoria: Literal[tuple(CATEGORIAS)]  # type: ignore[valid-type]
    idioma: str = Field(pattern=r"^[a-z]{2}$")
    edicion_es: str = ""
    capitulos: list[int] = Field(min_length=1)
    nivel: Literal["introductorio", "intermedio", "avanzado"]
    por_que_leerlo: str = Field(min_length=20)
    acceso: Literal["gratuito", "pago", "biblioteca"]
    url: str = ""

    @field_validator("capitulos")
    @classmethod
    def _rango(cls, v):
        if any(not 0 <= c <= CAPITULO_MAX for c in v):
            raise ValueError(f"capítulos fuera de rango 0..{CAPITULO_MAX}")
        return sorted(set(v))

    @field_validator("url")
    @classmethod
    def _url(cls, v):
        if v and not re.match(r"^https://[^\s\"'<>]+$", v):
            raise ValueError("la url debe ser https y sin espacios ni comillas")
        return v

    @property
    def historica(self) -> bool:
        return self.categoria in HISTORICAS


class Bibliografia(Modelo):
    version: Literal[1]
    obras: list[Obra] = Field(max_length=70)

    @model_validator(mode="after")
    def _ids(self):
        ids = [o.id for o in self.obras]
        repetidos = sorted({i for i in ids if ids.count(i) > 1})
        if repetidos:
            raise ValueError(f"ids repetidos: {repetidos}")
        return self

    def por_id(self) -> dict[str, Obra]:
        return {o.id: o for o in self.obras}
