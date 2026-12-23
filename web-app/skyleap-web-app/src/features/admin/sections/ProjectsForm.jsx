import FormField, { Entries } from '../components/FormField.jsx'
import TagInput from '../components/TagInput.jsx'

export default function ProjectsForm({ value, onChange }) {
  return (
    <Entries label="Project" items={value} onChange={onChange} createId empty={{ title: '', category: '', tags: [], visual: 'grid' }}>
      {(value, onChange) => (
        <>
          <FormField value={value} onChange={onChange} name="title" label="Title" />
          <FormField value={value} onChange={onChange} name="category" label="Category" />
          <FormField value={value} onChange={onChange} name="summary" label="Summary" type="textarea" rows={3} wide />
          <TagInput value={value} onChange={onChange} name="tags" label="Technology tags" />
          <FormField value={value} onChange={onChange} name="visual" label="Visualization">
            <option value="grid">Attention grid</option>
            <option value="flow">Pipeline diagram</option>
            <option value="layers">Architecture layers</option>
          </FormField>
          <FormField value={value} onChange={onChange} name="caseStudyUrl" label="Case study URL" type="url" optional />
          {value.visual === 'flow' && ['top', 'middle', 'bottom'].map((row) => (
            <TagInput key={row} name={row} label={'Diagram labels · ' + row} required
              value={value.flow ?? {}} onChange={(flow) => onChange({ ...value, flow })} />
          ))}
        </>
      )}
    </Entries>
  )
}
