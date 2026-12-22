import FormField, { Entries } from '../components/FormField.jsx'

export default function EducationForm({ value, onChange }) {
  return (
    <Entries label="Qualification" items={value} onChange={onChange} empty={{ college: '', course: '', stream: '' }}>
      {(value, onChange) => (
        <>
          <FormField value={value} onChange={onChange} name="college" label="College" wide />
          <FormField value={value} onChange={onChange} name="course" label="Course" />
          <FormField value={value} onChange={onChange} name="stream" label="Stream" />
        </>
      )}
    </Entries>
  )
}
