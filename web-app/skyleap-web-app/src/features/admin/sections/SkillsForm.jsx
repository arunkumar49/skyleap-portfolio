import FormField, { Entries } from '../components/FormField.jsx'
import TagInput from '../components/TagInput.jsx'

export default function SkillsForm({ value, onChange }) {
  return (
    <Entries label="Category" items={value} onChange={onChange} empty={{ title: '', items: [] }}>
      {(value, onChange) => (
        <>
          <FormField value={value} onChange={onChange} name="title" label="Category name" maxLength={60} wide />
          <TagInput value={value} onChange={onChange} name="items" label="Skills" required />
        </>
      )}
    </Entries>
  )
}
