import { ArrowLeft, Check, Minus, Plus, ShoppingBag, Trash2 } from 'lucide-react'
import { useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { BranchSelect, Empty, Heading, Pagination, ProductImage, Status } from './components'
import { dateTime, mxn } from './format'
import { errorMessage, query } from './http'
import { useResource, useStore } from './state'
import type { Branch, Order, Page } from './types'

export function Cart() {
  const { session, cart, setQuantity, clearCart, api } = useStore()
  const branches = useResource<Branch[]>('/sucursales')
  const navigate = useNavigate()
  const [selected, setSelected] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const retry = useRef<{ body: string; key: string } | null>(null)
  const seller = session?.user.rol === 'vendedor'
  const buyer = session?.user.rol === 'cliente' || seller
  const branch = seller ? String(session.user.sucursal_id ?? '') : selected
  const provisional = cart.reduce((sum, item) => sum + Math.round(Number(item.product.precio) * 100) * item.quantity, 0) / 100

  async function order(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || !buyer || !branch || !cart.length) return
    setBusy(true)
    setError('')
    const body = JSON.stringify({
      sucursal_id: Number(branch),
      items: cart.map(item => ({ producto_id: item.product.id, cantidad: item.quantity })),
    })
    const identity = `${session?.user.id}:${body}`
    if (retry.current?.body !== identity) retry.current = { body: identity, key: crypto.randomUUID() }
    try {
      const result = await api<Order>('/pedidos', {
        method: 'POST', body, headers: { 'Idempotency-Key': retry.current.key },
      })
      clearCart()
      navigate(`/pedidos/${result.id}`, { state: { confirmed: true }, replace: true })
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusy(false)
    }
  }

  return <>
    <Heading title="Tu carrito" description="Revisa las cantidades y elige la sucursal del pedido." />
    {!cart.length ? <Empty text="Tu carrito está vacío." label="Explorar catálogo" link="/" /> :
      <div className="cart-layout">
        <section className="panel">
          {cart.map(item => <div className="cart-line" key={item.product.id}>
            <ProductImage product={item.product} />
            <div><Link to={`/productos/${item.product.id}`}>{item.product.nombre}</Link><p>{mxn(item.product.precio)} c/u</p></div>
            <div className="quantity" aria-label={`Cantidad de ${item.product.nombre}`}>
              <button className="icon-button" type="button" disabled={busy || item.quantity <= 1}
                aria-label="Reducir cantidad" onClick={() => setQuantity(item.product, item.quantity - 1)}><Minus size={15} /></button>
              <output>{item.quantity}</output>
              <button className="icon-button" type="button" disabled={busy || item.quantity >= 10000} aria-label="Aumentar cantidad"
                onClick={() => setQuantity(item.product, item.quantity + 1)}><Plus size={15} /></button>
            </div>
            <button className="icon-button" type="button" disabled={busy} aria-label={`Quitar ${item.product.nombre}`}
              onClick={() => setQuantity(item.product, 0)}><Trash2 size={18} /></button>
          </div>)}
        </section>
        <form className="panel form-stack" onSubmit={order}>
          <h2>Resumen</h2>
          <label>Sucursal <BranchSelect branches={branches.data} value={branch} change={setSelected}
            empty="Selecciona una sucursal" disabled={busy || seller} /></label>
          <div className="summary-line"><span>Total estimado</span><strong>{mxn(provisional)} MXN</strong></div>
          <p className="field-note">La API confirma el precio y las existencias al registrar el pedido.</p>
          <Status error={error || branches.error} loading={branches.loading} />
          {buyer && <button className="button primary" disabled={!branch || busy}><ShoppingBag size={18} />
            {busy ? 'Confirmando…' : 'Confirmar pedido'}</button>}
          {!session && <Link className="button primary" to="/acceso" state={{ from: '/carrito' }}>Inicia sesión para continuar</Link>}
          {session && !buyer && <Status error="Tu rol no puede registrar pedidos." />}
        </form>
      </div>}
  </>
}

export function Orders() {
  const { id } = useParams()
  const [page, setPage] = useState(1)
  const orders = useResource<Page<Order>>(id ? null : '/pedidos' + query({ pagina: page }))
  const order = useResource<Order>(id ? '/pedidos/' + id : null)
  const branches = useResource<Branch[]>('/sucursales')
  const name = (branch: number) => branches.data?.find(item => item.id === branch)?.nombre ?? `Sucursal ${branch}`

  if (id) return <>
    <Link className="back-link" to="/pedidos"><ArrowLeft size={17} /> Todos los pedidos</Link>
    <Heading title={`Pedido #${id}`} />
    <Status error={order.error} loading={order.loading} />
    {order.data && <section className="panel">
      <div className="summary-line"><span className="stock-pill"><Check size={16} /> {order.data.estado}</span>
        <span>{name(order.data.sucursal_id)} · {dateTime(order.data.creado_en)}</span></div>
      <div className="table-scroll"><table><thead><tr><th>Producto</th><th>Cantidad</th><th>Precio unitario</th></tr></thead>
        <tbody>{order.data.detalle.map(line => <tr key={line.producto_id}>
          <td><Link to={`/productos/${line.producto_id}`}>Producto #{line.producto_id}</Link></td>
          <td>{line.cantidad}</td><td>{mxn(line.precio_unitario)}</td>
        </tr>)}</tbody>
      </table></div>
      <div className="summary-line"><span>Total del pedido</span><strong>{mxn(order.data.total)} MXN</strong></div>
    </section>}
  </>
  return <>
    <Heading title="Historial de pedidos" />
    <Status error={orders.error} loading={orders.loading} />
    {orders.data && (orders.data.items.length ? <div className="panel table-scroll">
      <table><thead><tr><th>Pedido</th><th>Sucursal</th><th>Fecha</th><th>Estado</th><th>Total MXN</th></tr></thead>
        <tbody>{orders.data.items.map(item => <tr key={item.id}>
          <td><Link to={`/pedidos/${item.id}`}>#{item.id}</Link></td><td>{name(item.sucursal_id)}</td>
          <td>{dateTime(item.creado_en)}</td><td><span className="stock-pill">{item.estado}</span></td>
          <td>{mxn(item.total)}</td>
        </tr>)}</tbody>
      </table>
    </div> : <Empty text="Aún no hay pedidos en este historial." />)}
    <Pagination data={orders.data} change={setPage} />
  </>
}
