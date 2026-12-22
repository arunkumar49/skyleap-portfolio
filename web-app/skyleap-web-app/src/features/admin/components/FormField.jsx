import { useId } from 'react'

export default function FormField({ label, name, value, onChange, type = 'text', wide, optional, children, ...props }) {
  const id = useId()
  const Control = type === 'textarea' ? 'textarea' : children ? 'select' : 'input'
  const inputType = Control === 'input' ? type : undefined
  const pattern = type === 'url' ? 'https://.+' : type === 'text' && !optional ? '.*\\S.*' : undefined
  const message = type === 'url' ? 'Enter a valid HTTPS link.'
    : type === 'email' ? 'Enter a valid email address.'
    : type === 'month' && props.min ? 'Choose an end month on or after the start month.'
    : 'Complete this field.'

  function validate(field) {
    if (!field) return
    const blank = !optional && field.value && !field.value.trim()
    const tooEarly = type === 'month' && field.value && props.min && field.value < props.min
    field.setCustomValidity(blank || tooEarly ? message : '')
  }

  return (
    <div className={wide ? 'admin-field admin-wide' : 'admin-field'}>
      <label htmlFor={id}>{label}{optional && <small>Optional</small>}</label>
      <Control id={id} type={inputType} value={value[name] ?? ''} ref={validate}
        onChange={(event) => onChange({ ...value, [name]: event.target.value })}
        required={!optional} pattern={pattern} aria-describedby={id + '-error'}
        placeholder={type === 'url' ? 'https://' : undefined} {...props}>{children}</Control>
      <span className="admin-error" id={id + '-error'}>{message}</span>
    </div>
  )
}

export function Entries({ items, onChange, label, empty, children }) {
  function add() {
    const rowKey = (items.at(-1)?.rowKey ?? -1) + 1
    onChange([...items, { ...empty, rowKey }])
  }

  return (
    <div className="admin-entries">
      {items.length === 0 && <p>No entries yet.</p>}
      {items.map((item, index) => (
        <fieldset key={item.rowKey}>
          <legend>{label} {index + 1}</legend>
          <div className="admin-grid">
            {children(item, (next) => onChange(items.map((row) => row === item ? next : row)))}
          </div>
          <button type="button" className="admin-remove" aria-label={'Remove ' + label + ' ' + (index + 1)}
            onClick={() => onChange(items.filter((row) => row !== item))}>Remove</button>
        </fieldset>
      ))}
      <button className="btn btn--outline" type="button" onClick={add}>+ Add {label.toLowerCase()}</button>
    </div>
  )
}
