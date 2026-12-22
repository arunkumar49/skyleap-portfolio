import { useId, useState } from 'react'

export default function TagInput({ label, name, value, onChange, required = false }) {
  const id = useId()
  const [text, setText] = useState('')
  const [notice, setNotice] = useState('')
  const tags = value[name] ?? []

  function add() {
    const tag = text.trim()
    setText('')
    if (!tag) return
    if (tags.some((item) => item.toLowerCase() === tag.toLowerCase())) {
      setNotice('Already added.')
      return
    }
    onChange({ ...value, [name]: [...tags, tag] })
  }

  return (
    <div className="admin-field admin-wide">
      <label htmlFor={id}>{label}</label>
      <div className="admin-tags">
        {tags.map((tag, index) => (
          <button type="button" key={index} aria-label={'Remove ' + tag}
            onClick={() => onChange({ ...value, [name]: tags.filter((_, i) => i !== index) })}>
            {tag} ×
          </button>
        ))}
        <input id={id} value={text} placeholder="Type and press Enter" required={required && !tags.length}
          onChange={(event) => {
            setText(event.target.value)
            setNotice('')
          }}
          onBlur={add} onKeyDown={(event) => {
            if (event.key === 'Enter' && !event.nativeEvent.isComposing) {
              event.preventDefault()
              add()
            }
          }} />
      </div>
      {notice && <small role="status">{notice}</small>}
      {required && <span className="admin-error">Add at least one item.</span>}
    </div>
  )
}
