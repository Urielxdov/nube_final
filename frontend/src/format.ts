const currency = new Intl.NumberFormat('es-MX', { style: 'currency', currency: 'MXN', currencyDisplay: 'narrowSymbol' })
const dates = new Intl.DateTimeFormat('es-MX', {
  dateStyle: 'medium', timeStyle: 'short', timeZone: 'America/Mexico_City',
})

export const mxn = (value: string | number) => currency.format(Number(value))
export const dateTime = (value: string) => dates.format(new Date(value))
export const positivePage = (value: string | null) => /^\d{1,4}$/.test(value ?? '') ? Math.max(1, Number(value)) : 1
