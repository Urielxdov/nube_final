import { Plus, Save, UploadCloud, X } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { BranchSelect, Empty, Heading, Pagination, Status } from './components'
import { dateTime, mxn } from './format'
import { ApiError, errorMessage, query } from './http'
import { useResource, useStore } from './state'
import type { Branch, Page, Product, ProductFields, Role, Stock, Upload, User } from './types'

export function Inventory() {
  const { session } = useStore()
  const [branch, setBranch] = useState('')
  const [product, setProduct] = useState('')
  const [name, setName] = useState('')
  const [page, setPage] = useState(1)
  const [revision, setRevision] = useState(0)
  const [editing, setEditing] = useState<Stock | null>(null)
  const [notice, setNotice] = useState('')
  const branches = useResource<Branch[]>('/sucursales')
  const candidates = useResource<Page<Product>>(name ? '/productos' + query({ buscar: name, limite: 25 }) : null)
  const stocks = useResource<Page<Stock>>(
    '/inventario' + query({ sucursal_id: branch, producto_id: product, pagina: page }), revision,
  )
  const role = session?.user.rol
  return <>
    <Heading title="Inventario" description="Consulta existencias por producto o sucursal." />
    <div className="filter-bar panel">
      <label>Sucursal <BranchSelect branches={branches.data} value={branch} change={value => { setBranch(value); setPage(1) }}
        empty="Todas las sucursales" /></label>
      <label>Buscar producto
        <input type="search" placeholder="Nombre o SKU" maxLength={120} value={name} onChange={event => setName(event.target.value)} />
      </label>
      <label>Producto<select value={product} onChange={event => { setProduct(event.target.value); setPage(1) }}>
        <option value="">Todos los productos</option>
        {candidates.data?.items.map(item => <option key={item.id} value={item.id}>{item.nombre} · {item.sku}</option>)}
        {product && !candidates.data?.items.some(item => String(item.id) === product) &&
          <option value={product}>Producto #{product}</option>}
      </select></label>
    </div>
    {editing && <StockEditor stock={editing} cancel={() => setEditing(null)}
      done={() => { setRevision(value => value + 1); setNotice('Existencia actualizada y movimiento registrado.'); setEditing(null) }} />}
    <Status error={stocks.error ?? branches.error ?? candidates.error} loading={stocks.loading} notice={notice} />
    {stocks.data && (stocks.data.items.length ? <div className="panel table-scroll">
      <table><thead><tr><th>Producto</th><th>Sucursal</th><th>Existencia</th><th>Actualización</th>
        {(role === 'admin' || role === 'almacenista') && <th>Acción</th>}</tr></thead>
        <tbody>{stocks.data.items.map(stock => <tr key={`${stock.producto_id}-${stock.sucursal_id}`}>
          <td><Link to={`/productos/${stock.producto_id}`}>{stock.producto}</Link></td>
          <td>{stock.sucursal}</td><td><span className={stock.existencia < 5 ? 'stock-pill depleted' : 'stock-pill'}>{stock.existencia}</span></td>
          <td>{dateTime(stock.actualizado_en)}</td>
          {(role === 'admin' || role === 'almacenista') && <td>
            {(role === 'admin' || session?.user.sucursal_id === stock.sucursal_id) &&
              <button className="text-button" onClick={() => { setNotice(''); setEditing(stock); window.scrollTo(0, 0) }}>Ajustar</button>}
          </td>}
        </tr>)}</tbody>
      </table>
    </div> : <Empty text="No se encontraron existencias para estos filtros." />)}
    <Pagination data={stocks.data} change={setPage} />
  </>
}

function StockEditor({ stock, done, cancel }: { stock: Stock; done: () => void; cancel: () => void }) {
  const { api } = useStore()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const value = new FormData(event.currentTarget).get('cantidad')
    setBusy(true)
    setError('')
    try {
      await api(`/inventario/${stock.producto_id}/${stock.sucursal_id}`, {
        method: 'PATCH', body: JSON.stringify({ cantidad: Number(value) }),
      })
      done()
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusy(false)
    }
  }
  return <form onSubmit={submit} className="panel editor">
    <h2>Ajustar {stock.producto}</h2><p>{stock.sucursal} · {stock.existencia} unidades</p>
    <label>Variación <input key={`${stock.producto_id}-${stock.sucursal_id}`} name="cantidad" type="number" required
      min={-1000000} max={1000000} step={1} placeholder="Ejemplo: -2 o 5" /></label>
    <Status error={error} />
    <div className="button-row"><button className="button primary" disabled={busy}>Guardar ajuste</button>
      <button className="button secondary" type="button" disabled={busy} onClick={cancel}>Cancelar</button></div>
  </form>
}

export function ProductsAdmin() {
  const { api } = useStore()
  const [page, setPage] = useState(1)
  const [filter, setFilter] = useState('')
  const [revision, setRevision] = useState(0)
  const [editor, setEditor] = useState<Product | 'new' | null>(null)
  const [upload, setUpload] = useState<Product | null>(null)
  const [archive, setArchive] = useState<Product | null>(null)
  const [busy, setBusy] = useState(false)
  const [feedback, setFeedback] = useState<{ notice?: string; error?: string }>({})
  const products = useResource<Page<Product>>('/productos/admin' + query({ buscar: filter, pagina: page }), revision)

  function saved(notice: string) {
    setFeedback({ notice })
    setEditor(null)
    setUpload(null)
    setArchive(null)
    setRevision(current => current + 1)
  }

  async function deactivate() {
    if (!archive) return
    setBusy(true)
    setFeedback({})
    try {
      await api('/productos/' + archive.id, { method: 'DELETE' })
      saved('Producto dado de baja.')
    } catch (caught) {
      setFeedback({ error: errorMessage(caught) })
    } finally {
      setBusy(false)
    }
  }

  return <>
    <Heading title="Administrar productos">
      <button className="button primary" onClick={() => { setEditor('new'); setUpload(null); setArchive(null) }}><Plus size={18} /> Nuevo producto</button>
    </Heading>
    {editor && <ProductEditor key={editor === 'new' ? 'new' : editor.id} product={editor === 'new' ? null : editor}
      done={() => saved('Producto guardado.')} cancel={() => setEditor(null)} />}
    {upload && <ImageEditor key={upload.id} product={upload} done={() => saved('Imagen asociada al producto.')} cancel={() => setUpload(null)} />}
    {archive && <section className="panel editor"><h2>Dar de baja {archive.nombre}</h2>
      <p>El producto saldrá del catálogo. Su historial permanecerá disponible.</p>
      <div className="button-row"><button className="button danger" disabled={busy} onClick={deactivate}>Confirmar baja</button>
        <button className="button secondary" disabled={busy} onClick={() => setArchive(null)}>Cancelar</button></div>
    </section>}
    <div className="filter-bar panel"><label>Buscar producto
      <input type="search" placeholder="Nombre o SKU" maxLength={120} value={filter}
        onChange={event => { setFilter(event.target.value); setPage(1) }} /></label></div>
    <Status loading={products.loading} error={feedback.error ?? products.error} notice={feedback.notice} />
    {products.data && (products.data.items.length ? <div className="panel table-scroll">
      <table><thead><tr><th>SKU</th><th>Producto</th><th>Categoría</th><th>Precio MXN</th><th>Estado</th><th>Acciones</th></tr></thead>
        <tbody>{products.data.items.map(item => <tr key={item.id}>
          <td>{item.sku}</td><td>{item.nombre}</td><td>{item.categoria}</td><td>{mxn(item.precio)}</td>
          <td>{item.activo ? 'Activo' : 'Baja'}</td><td><div className="table-actions">
            <button className="text-button" onClick={() => { setEditor(item); setUpload(null); setArchive(null); window.scrollTo(0, 0) }}>Editar</button>
            {item.activo && <>
              <button className="text-button" aria-label={`Imagen de ${item.nombre}`}
                onClick={() => { setUpload(item); setEditor(null); setArchive(null); window.scrollTo(0, 0) }}>Imagen</button>
              <button className="text-button caution" onClick={() => { setArchive(item); setEditor(null); setUpload(null); window.scrollTo(0, 0) }}>Dar de baja</button>
            </>}
          </div></td>
        </tr>)}</tbody></table>
    </div> : <Empty text="No se encontraron productos." />)}
    <Pagination change={setPage} data={products.data} />
  </>
}

function ProductEditor({ product, done, cancel }: { product: Product | null; done: () => void; cancel: () => void }) {
  const { api } = useStore()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = Object.fromEntries(new FormData(event.currentTarget)) as ProductFields
    setBusy(true)
    setError('')
    try {
      await api<Product>(product ? '/productos/' + product.id : '/productos', {
        method: product ? 'PUT' : 'POST', body: JSON.stringify(fields),
      })
      done()
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusy(false)
    }
  }
  return <form className="panel editor" onSubmit={submit}>
    <h2>{product ? 'Editar producto' : 'Nuevo producto'}</h2>
    <div className="form-grid">
      <label>SKU<input name="sku" defaultValue={product?.sku} required minLength={2} maxLength={40} /></label>
      <label>Nombre<input name="nombre" defaultValue={product?.nombre} required minLength={2} maxLength={150} /></label>
      <label>Precio MXN<input name="precio" type="number" step="0.01" min="0.01" max="9999999999.99" defaultValue={product?.precio} required /></label>
      <label>Categoría<input name="categoria" defaultValue={product?.categoria} required minLength={2} maxLength={80} /></label>
      <label className="span-all">Descripción<textarea name="descripcion" defaultValue={product?.descripcion} required minLength={2} maxLength={4000} /></label>
    </div>
    <Status error={error} />
    <div className="button-row"><button className="button primary" disabled={busy}><Save size={17} /> Guardar producto</button>
      <button className="button secondary" type="button" disabled={busy} onClick={cancel}>Cancelar</button></div>
  </form>
}

function ImageEditor({ product, done, cancel }: { product: Product; done: () => void; cancel: () => void }) {
  const { api } = useStore()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const file = new FormData(event.currentTarget).get('archivo')
    if (!(file instanceof File) || !file.size || file.size > 5 * 1024 * 1024 || !['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      setError('Selecciona una imagen JPEG, PNG o WebP de hasta 5 MB.')
      return
    }
    setBusy(true)
    setError('')
    const path = `/productos/${product.id}/imagen`
    try {
      const upload = await api<Upload>(path + '/presign', {
        method: 'POST', body: JSON.stringify({ tipo: file.type }),
      })
      if (file.size > upload.max_bytes) throw new ApiError(422, 'La imagen supera el tamaño permitido.')
      const data = new FormData()
      for (const [key, value] of Object.entries(upload.campos)) data.append(key, value)
      data.append('file', file)
      const uploaded = await fetch(upload.url, { method: 'POST', body: data })
      if (!uploaded.ok) throw new ApiError(uploaded.status, 'El almacenamiento rechazó la carga. Intenta de nuevo.')
      await api<Product>(path + '/confirmar', {
        method: 'POST', body: JSON.stringify({ confirmacion: upload.confirmacion }),
      })
      done()
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusy(false)
    }
  }
  return <form className="panel editor" onSubmit={submit}>
    <h2>Imagen de {product.nombre}</h2>
    <label>Archivo de imagen<input name="archivo" type="file" accept="image/jpeg,image/png,image/webp" required /></label>
    <p className="field-note">JPEG, PNG o WebP de hasta 5 MB y 20 megapíxeles.</p>
    <Status error={error} />
    <div className="button-row"><button className="button primary" disabled={busy}><UploadCloud size={18} /> {busy ? 'Subiendo…' : 'Subir imagen'}</button>
      <button className="button secondary" type="button" disabled={busy} onClick={cancel}>Cancelar</button></div>
  </form>
}

const roles: Role[] = ['cliente', 'vendedor', 'almacenista', 'admin', 'gerencia']

export function UsersAdmin() {
  const { session } = useStore()
  const [page, setPage] = useState(1)
  const [revision, setRevision] = useState(0)
  const [selected, setSelected] = useState<User | null>(null)
  const [notice, setNotice] = useState('')
  const branches = useResource<Branch[]>('/sucursales')
  const users = useResource<Page<User>>('/usuarios' + query({ pagina: page }), revision)
  return <>
    <Heading title="Administrar usuarios" description="Asigna roles de aplicación y sucursales al personal." />
    {selected && <UserEditor key={selected.id} user={selected} branches={branches.data} cancel={() => setSelected(null)}
      done={() => { setSelected(null); setRevision(current => current + 1); setNotice('Permisos guardados.') }} />}
    <Status error={users.error ?? branches.error} loading={users.loading} notice={notice} />
    {users.data && <div className="panel table-scroll"><table>
      <thead><tr><th>Nombre</th><th>Correo</th><th>Rol</th><th>Sucursal</th><th>Acción</th></tr></thead>
      <tbody>{users.data.items.map(user => <tr key={user.id}>
        <td>{user.nombre}</td><td>{user.correo}</td><td>{user.rol}</td>
        <td>{branches.data?.find(branch => branch.id === user.sucursal_id)?.nombre ?? '—'}</td>
        <td>{user.id !== session?.user.id && <button className="text-button"
          onClick={() => { setSelected(user); setNotice(''); window.scrollTo(0, 0) }}>Permisos</button>}</td>
      </tr>)}</tbody>
    </table></div>}
    <Pagination data={users.data} change={setPage} />
  </>
}

function UserEditor({ user, branches, done, cancel }: { user: User; branches?: Branch[]; done: () => void; cancel: () => void }) {
  const { api } = useStore()
  const [role, setRole] = useState<Role>(user.rol)
  const [branch, setBranch] = useState(String(user.sucursal_id ?? ''))
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const requires = role === 'vendedor' || role === 'almacenista'
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await api('/usuarios/' + user.id, {
        method: 'PATCH', body: JSON.stringify({ rol: role, sucursal_id: role !== 'cliente' && branch ? Number(branch) : null }),
      })
      done()
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusy(false)
    }
  }
  return <form className="panel editor" onSubmit={submit}>
    <h2>Permisos de {user.nombre}</h2>
    <div className="form-grid">
      <label>Rol<select value={role} onChange={event => setRole(event.target.value as Role)}>
        {roles.map(value => <option value={value} key={value}>{value}</option>)}
      </select></label>
      <label>Sucursal <BranchSelect value={role === 'cliente' ? '' : branch} change={setBranch} branches={branches}
        disabled={role === 'cliente'} empty={requires ? 'Selecciona una sucursal' : 'Sin sucursal'} /></label>
    </div>
    <Status error={error} />
    <div className="button-row"><button className="button primary" disabled={busy || (requires && !branch)}><Save size={17} /> Guardar permisos</button>
      <button className="button secondary" type="button" disabled={busy} onClick={cancel}><X size={17} /> Cancelar</button></div>
  </form>
}
