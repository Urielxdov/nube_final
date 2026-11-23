import { ArrowRight } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { Heading, Status } from './components'
import { errorMessage, request } from './http'
import { useStore } from './state'
import type { User } from './types'

export function Access() {
  const { session, setSession } = useStore()
  const location = useLocation()
  const navigate = useNavigate()
  const [register, setRegister] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const next = typeof location.state?.from === 'string' && /^\/(?!\/)/.test(location.state.from) ? location.state.from : '/'
  if (session) return <Navigate to={next} replace />

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setNotice('')
    const form = event.currentTarget
    const fields = Object.fromEntries(new FormData(form))
    try {
      if (register) {
        const result = await request<{ mensaje: string }>('/auth/registro', undefined, {
          method: 'POST', body: JSON.stringify(fields),
        })
        setRegister(false)
        setNotice(result.mensaje)
        form.reset()
      } else {
        const token = await request<{ access_token: string }>('/auth/login', undefined, {
          method: 'POST', body: JSON.stringify(fields),
        })
        const user = await request<User>('/auth/me', token.access_token)
        setSession({ user, token: token.access_token })
        navigate(next, { replace: true })
      }
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusy(false)
    }
  }

  return <section className="auth-panel panel">
    <Heading title={register ? 'Crea tu cuenta' : 'Inicia sesión'}
      description={register ? 'Regístrate para levantar pedidos y consultar tu historial.' : 'Accede a tus pedidos o a las funciones de tu sucursal.'} />
    <Status error={error} notice={notice} />
    <form onSubmit={submit} className="form-stack">
      {register && <label>Nombre<input name="nombre" required minLength={2} maxLength={100} autoComplete="name" /></label>}
      <label>Correo electrónico<input name="correo" type="email" required maxLength={254} autoComplete="email" /></label>
      <label>Contraseña<input name="contrasena" type="password" required
        minLength={register ? 12 : 1} maxLength={register ? 72 : 4096}
        autoComplete={register ? 'new-password' : 'current-password'} /></label>
      {register && <p className="field-note">Usa al menos 12 caracteres, una mayúscula, un número y un símbolo.
        Utiliza datos ficticios. Consulta el <Link to="/privacidad">aviso de privacidad</Link>.</p>}
      <button className="button primary" disabled={busy}>{busy ? 'Procesando…' : register ? 'Registrarme' : 'Entrar'} <ArrowRight size={17} /></button>
    </form>
    <button className="text-button" type="button" disabled={busy}
      onClick={() => { setRegister(!register); setError(''); setNotice('') }}>
      {register ? 'Ya tengo cuenta' : 'Crear cuenta'}
    </button>
  </section>
}

export function Privacy() {
  return <article className="panel prose">
    <h1>Aviso de privacidad del prototipo</h1>
    <p>TecnoSoluciones Global es un caso ficticio del Instituto Tecnológico de León. El entorno se usa para demostrar
      registro de usuarios, inventario y pedidos en la asignatura Servicios en la Nube.</p>
    <p>Usa un nombre, correo y contraseña exclusivos de la práctica. La aplicación conserva el nombre, el correo, un
      hash de la contraseña, el historial de pedidos y los movimientos de inventario necesarios para mostrar su operación.
      El prototipo simula los pedidos sin solicitar datos de pago, teléfono ni domicilio.</p>
    <p>El equipo académico controla los datos de la práctica. Para consultar o pedir su revisión o eliminación al cierre del laboratorio,
      contacta al responsable del entorno asignado por el equipo o por la docente.</p>
  </article>
}
