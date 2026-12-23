import FormField, { Entries } from '../components/FormField.jsx'
import TagInput from '../components/TagInput.jsx'

export default function ResearchForm({ value, onChange }) {
  return (
    <Entries label="Research entry" items={value} onChange={onChange} createId empty={{ title: '', body: '', focus: [] }}>
      {(value, onChange) => (
        <>
          <FormField value={value} onChange={onChange} name="title" label="Title" wide />
          <FormField value={value} onChange={onChange} name="body" label="Description" type="textarea" rows={4} wide />
          <TagInput value={value} onChange={onChange} name="focus" label="Focus areas" />
        </>
      )}
    </Entries>
  )
}
