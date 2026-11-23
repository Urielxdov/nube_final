import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Boxes, ChartNoAxesCombined, Store } from 'lucide-react'
import { Empty, Heading, Status } from './components'
import { mxn } from './format'
import { useResource } from './state'
import type { Summary } from './types'

const compactCurrency = new Intl.NumberFormat('es-MX', {
  style: 'currency', currency: 'MXN', currencyDisplay: 'narrowSymbol', notation: 'compact', maximumFractionDigits: 1,
})

export function Dashboard() {
  const { data, error, loading } = useResource<Summary>('/reportes/resumen')
  const total = data?.ventas_sucursal.reduce((sum, group) => sum + Number(group.total), 0) ?? 0
  return <>
    <Heading title="Tablero gerencial" description="Ventas de los últimos 30 días y existencias actuales." />
    <Status error={error} loading={loading} />
    {data && <>
      <div className="metrics">
        <div className="panel metric"><ChartNoAxesCombined /><span>Ventas en MXN</span><strong>{mxn(total)}</strong></div>
        <div className="panel metric"><Store /><span>Sucursales</span><strong>{data.ventas_sucursal.length}</strong></div>
        <div className="panel metric"><Boxes /><span>Registros con stock bajo</span><strong>{data.total_stock_bajo}</strong></div>
      </div>
      <div className="charts">
        <section className="panel"><h2>Ventas diarias</h2>
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={data.ventas_diarias.map(row => ({ ...row, total: Number(row.total) }))}>
              <CartesianGrid stroke="#e4eae6" vertical={false} />
              <XAxis dataKey="fecha" tickFormatter={value => String(value).slice(5)} minTickGap={24} />
              <YAxis width={75} tick={{ fontSize: 12 }} tickFormatter={value => compactCurrency.format(value)} />
              <Tooltip formatter={value => [mxn(Number(value)), 'Ventas MXN']} />
              <Area type="monotone" dataKey="total" stroke="#176b48" fill="#c6e9cd" isAnimationActive={false} />
            </AreaChart>
          </ResponsiveContainer>
        </section>
        <section className="panel"><h2>Ventas por sucursal</h2>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart layout="vertical" margin={{ right: 20 }} data={data.ventas_sucursal.map(row => ({ ...row, total: Number(row.total) }))}>
              <CartesianGrid stroke="#e4eae6" horizontal={false} />
              <XAxis type="number" tick={{ fontSize: 12 }} tickFormatter={value => compactCurrency.format(value)} minTickGap={15} />
              <YAxis type="category" dataKey="sucursal" width={86} interval={0} tick={{ fontSize: 12 }} />
              <Tooltip formatter={value => [mxn(Number(value)), 'Ventas MXN']} />
              <Bar dataKey="total" fill="#176b48" radius={[0, 5, 5, 0]} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </section>
      </div>
      <div className="charts">
        <section className="panel table-scroll"><h2>Productos más vendidos</h2>
          {data.top_productos.length ? <table><thead><tr><th>Producto</th><th>Unidades</th></tr></thead>
            <tbody>{data.top_productos.map(row => <tr key={row.producto_id}><td>{row.producto}</td><td>{row.unidades}</td></tr>)}</tbody>
          </table> : <Empty text="No hay ventas registradas en el periodo." />}
        </section>
        <section className="panel table-scroll"><h2>Existencias menores a 5</h2>
          {data.total_stock_bajo > data.stock_bajo.length && <p>Mostrando {data.stock_bajo.length} de {data.total_stock_bajo} registros.</p>}
          {data.stock_bajo.length ? <div className="stock-scroll"><table><thead><tr><th>Producto</th><th>Sucursal</th><th>Unidades</th></tr></thead>
            <tbody>{data.stock_bajo.map(row => <tr key={`${row.producto_id}-${row.sucursal_id}`}>
              <td>{row.producto}</td><td>{row.sucursal}</td><td>{row.existencia}</td>
            </tr>)}</tbody>
          </table></div> : <Empty text="Todos los registros tienen al menos 5 unidades." />}
        </section>
      </div>
    </>}
  </>
}
