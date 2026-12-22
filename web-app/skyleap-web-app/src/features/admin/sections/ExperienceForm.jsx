import FormField, { Entries } from '../components/FormField.jsx'

export default function ExperienceForm({ value, onChange }) {
  return (
    <div className="admin-grid">
      <FormField value={value} onChange={onChange} name="period" label="Experience period" wide />
      <FormField value={value} onChange={onChange} name="summary" label="Summary" type="textarea" wide />
      <Entries label="Position" items={value.history} empty={{ jobTitle: '', company: '', startDate: '', endDate: '' }}
        onChange={(history) => onChange({ ...value, history })}>
        {(job, edit) => (
          <>
            <FormField value={job} onChange={edit} name="jobTitle" label="Job title" maxLength={100} />
            <FormField value={job} onChange={edit} name="company" label="Company" maxLength={100} />
            <FormField value={job} onChange={edit} name="startDate" label="Start month" type="month"
              pattern="[0-9]{4}-(0[1-9]|1[0-2])" />
            <FormField value={job} onChange={edit} name="endDate" label="End month" type="month"
              pattern="[0-9]{4}-(0[1-9]|1[0-2])" min={job.startDate} disabled={job.endDate === null} />
            <label className="admin-wide">
              <input type="checkbox" checked={job.endDate === null}
                onChange={(event) => edit({ ...job, endDate: event.target.checked ? null : '' })} />
              I currently work here
            </label>
            <FormField value={job} onChange={edit} name="description" label="Description"
              type="textarea" rows={3} maxLength={2000} wide />
          </>
        )}
      </Entries>
    </div>
  )
}
