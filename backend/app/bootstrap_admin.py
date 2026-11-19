from argparse import ArgumentParser
from getpass import getpass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .auth import hash_password
from .db import engine
from .models import Usuario
from .schemas import Registro


def main():
    parser = ArgumentParser(description="Crea la primera cuenta administrativa desde una sesión autorizada.")
    parser.add_argument("correo")
    parser.add_argument("--nombre", default="Administración TecnoSoluciones")
    args = parser.parse_args()
    password = getpass("Contraseña inicial: ")
    if password != getpass("Repite la contraseña: "):
        raise SystemExit("Las contraseñas deben coincidir.")
    payload = Registro(nombre=args.nombre, correo=args.correo, contrasena=password)
    with Session(engine()) as db, db.begin():
        db.execute(select(func.pg_advisory_xact_lock(31260801)))
        if db.scalar(select(Usuario.id).where(Usuario.rol == "admin").limit(1)):
            raise SystemExit("Ya existe un administrador. Usa el panel de gestión de usuarios.")
        if db.scalar(select(Usuario.id).where(Usuario.correo == payload.correo.lower())):
            raise SystemExit("El correo ya corresponde a una cuenta.")
        db.add(
            Usuario(
                nombre=payload.nombre,
                correo=payload.correo.lower(),
                hash_contrasena=hash_password(password),
                rol="admin",
            )
        )
    print("Cuenta administrativa creada.")


if __name__ == "__main__":
    main()
