import { Activity, ArrowRight, Boxes, CircleUserRound, Layers3, LogOut, Package, Search, ShoppingBag, UsersRound } from 'lucide-react'
import { lazy, Suspense } from 'react'
import type { ReactNode } from 'react'
import { Link, Navigate, NavLink, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { Status } from './components'
import { Catalog, ProductDetail } from './catalog'
import { Access, Privacy } from './access'
import { Cart, Orders } from './orders'
import { Inventory, ProductsAdmin, UsersAdmin } from './staff'
import { useStore } from './state'
import type { Role } from './types'

const Dashboard = lazy(() => import('./dashboard').then(module => ({ default: module.Dashboard })))

export function App() {
  const { session, setSession, expired, cart, clearCart } = useStore()
  const role = session?.user.rol
  const navigate = useNavigate()
  const count = cart.reduce((sum, item) => sum + item.quantity, 0)
  return <>
    <a className="skip" href="#contenido">Ir al contenido</a>
    <header className="site-header">
      <div className="wrap header-inner">
        <Link to="/" className="brand" aria-label="TecnoSoluciones Global, inicio">
          <span className="brand-mark"><Layers3 size={22} aria-hidden="true" /></span>
          <span>Tecno<span className="brand-accent">Soluciones</span><small>GLOBAL</small></span>
        </Link>
        <nav className="main-nav" aria-label="Principal">
          <NavLink to="/" end><Search size={16} /> Catálogo</NavLink>
          <NavLink to="/inventario"><Boxes size={16} /> Inventario</NavLink>
          {role && <NavLink to="/pedidos"><Package size={16} /> Pedidos</NavLink>}
          {(role === 'admin' || role === 'gerencia') && <NavLink to="/tablero"><Activity size={16} /> Tablero</NavLink>}
          {role === 'admin' && <>
            <NavLink to="/admin/productos"><Layers3 size={16} /> Productos</NavLink>
            <NavLink to="/admin/usuarios"><UsersRound size={16} /> Usuarios</NavLink>
          </>}
        </nav>
        <div className="header-actions">
          {(!role || role === 'cliente' || role === 'vendedor') && <Link
            to="/carrito" className="icon-button" aria-label={`Carrito, ${count} unidades`} title="Carrito"
          ><ShoppingBag size={20} />{count > 0 && <span>{count}</span>}</Link>}
          {session
            ? <button className="icon-button logout" title="Cerrar sesión" aria-label="Cerrar sesión"
              onClick={() => { setSession(null); clearCart(); navigate('/') }}><LogOut size={19} /></button>
            : <Link to="/acceso" className="button compact secondary"><CircleUserRound size={17} /> Entrar</Link>}
        </div>
      </div>
    </header>
    <main id="contenido" className="wrap main-content">
      {expired && <Status error="La sesión expiró. Inicia sesión para continuar." />}
      {session && <div className="session-label">{session.user.nombre} <span>{session.user.rol}</span></div>}
      <Routes>
        <Route path="/" element={<Catalog />} />
        <Route path="/productos/:id" element={<ProductDetail />} />
        <Route path="/inventario" element={<Inventory />} />
        <Route path="/acceso" element={<Access />} />
        <Route path="/privacidad" element={<Privacy />} />
        <Route path="/carrito" element={<Cart />} />
        <Route path="/pedidos/:id?" element={<Protected><Orders /></Protected>} />
        <Route path="/tablero" element={<Protected roles={['admin', 'gerencia']}>
          <Suspense fallback={<Status loading />}><Dashboard /></Suspense>
        </Protected>} />
        <Route path="/admin/productos" element={<Protected roles={['admin']}><ProductsAdmin /></Protected>} />
        <Route path="/admin/usuarios" element={<Protected roles={['admin']}><UsersAdmin /></Protected>} />
        <Route path="*" element={<Missing />} />
      </Routes>
    </main>
    <footer className="site-footer"><div className="wrap footer-inner">
      <span>TecnoSoluciones Global · Prototipo académico</span>
      <Link to="/privacidad">Aviso de privacidad</Link>
    </div></footer>
  </>
}

function Protected({ roles, children }: { roles?: Role[]; children: ReactNode }) {
  const { session } = useStore()
  const { pathname } = useLocation()
  if (!session) return <Navigate to="/acceso" state={{ from: pathname }} replace />
  if (roles && !roles.includes(session.user.rol)) return <Status error="Tu rol no tiene acceso a esta pantalla." />
  return children
}

function Missing() {
  return <section className="panel"><h1>Página no encontrada</h1>
    <Link className="button primary" to="/">Ir al catálogo <ArrowRight size={17} /></Link>
  </section>
}
