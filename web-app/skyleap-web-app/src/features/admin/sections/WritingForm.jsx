import FormField, { Entries } from '../components/FormField.jsx'

export default function WritingForm({ value, onChange }) {
  return (
    <Entries label="Article" items={value} onChange={onChange} createId empty={{ title: '', category: '', date: '', summary: '', url: '' }}>
      {(value, onChange) => (
        <>
          <FormField value={value} onChange={onChange} name="title" label="Title" />
          <FormField value={value} onChange={onChange} name="category" label="Category" />
          <FormField value={value} onChange={onChange} name="date" label="Publication date" type="date" />
          <FormField value={value} onChange={onChange} name="url" label="Article URL" type="url" />
          <FormField value={value} onChange={onChange} name="summary" label="Summary" type="textarea" rows={4} wide />
        </>
      )}
    </Entries>
  )
}
