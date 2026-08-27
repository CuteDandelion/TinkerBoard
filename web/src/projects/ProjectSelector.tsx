import {
  useEffect,
  useId,
  useRef,
  useState,
  type ChangeEvent,
  type KeyboardEvent,
} from 'react'
import {
  relativeTime,
  type Project,
} from '../lib/storage'

function ChevronDown() {
  return (
    <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true">
      <path
        d="M2.5 4.5 6 8l3.5-3.5"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.25"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

type ProjectSelectorProps = {
  projects: Project[]
  activeId: string
  onSelect: (id: string) => void
  onNew: () => void
  onRename: (title: string) => void
  onImport: (file: File) => Promise<string | null>
  onExport: () => void
  onDelete: () => void
}

export function ProjectSelector({
  projects,
  activeId,
  onSelect,
  onNew,
  onRename,
  onImport,
  onExport,
  onDelete,
}: ProjectSelectorProps) {
  const [open, setOpen] = useState(false)
  const [renaming, setRenaming] = useState(false)
  const [draft, setDraft] = useState('')
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [importError, setImportError] = useState<string | null>(null)
  const wrapRef = useRef<HTMLDivElement>(null)
  const fileRef = useRef<HTMLInputElement>(null)
  const renameRef = useRef<HTMLInputElement>(null)
  const menuId = useId()
  const active = projects.find((project) => project.id === activeId) ?? projects[0]
  const canDelete = projects.length > 1
  const sorted = [...projects].sort((a, b) =>
    a.id === activeId ? -1 : b.id === activeId ? 1 : b.updatedAt.localeCompare(a.updatedAt),
  )

  useEffect(() => {
    if (!open) {
      return
    }
    function onPointerDown(event: PointerEvent) {
      if (!wrapRef.current?.contains(event.target as Node)) {
        setOpen(false)
        setConfirmDelete(false)
        setImportError(null)
      }
    }
    function onKeyDown(event: globalThis.KeyboardEvent) {
      if (event.key === 'Escape') {
        setOpen(false)
        setConfirmDelete(false)
        setImportError(null)
      }
    }
    document.addEventListener('pointerdown', onPointerDown)
    document.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('pointerdown', onPointerDown)
      document.removeEventListener('keydown', onKeyDown)
    }
  }, [open])

  useEffect(() => {
    if (renaming) {
      renameRef.current?.focus()
      renameRef.current?.select()
    }
  }, [renaming])

  function startRename() {
    setOpen(false)
    setConfirmDelete(false)
    setDraft(active.title)
    setRenaming(true)
  }

  function commitRename() {
    const title = draft.trim() || 'Untitled'
    setRenaming(false)
    if (title !== active.title) {
      onRename(title)
    }
  }

  function onRenameKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'Enter') {
      event.preventDefault()
      commitRename()
    }
    if (event.key === 'Escape') {
      event.preventDefault()
      setRenaming(false)
    }
  }

  async function onFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) {
      return
    }
    const error = await onImport(file)
    if (error) {
      setImportError(error)
      setOpen(true)
      return
    }
    setImportError(null)
    setOpen(false)
    setConfirmDelete(false)
  }

  if (renaming) {
    return (
      <div className="project-wrap">
        <input
          ref={renameRef}
          className="project-rename"
          value={draft}
          aria-label="Project name"
          onChange={(event) => setDraft(event.target.value)}
          onBlur={commitRename}
          onKeyDown={onRenameKeyDown}
        />
      </div>
    )
  }

  return (
    <div className="project-wrap" ref={wrapRef}>
      <button
        type="button"
        className="project-btn"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={menuId}
        onClick={() => {
          setOpen((value) => !value)
          setConfirmDelete(false)
          setImportError(null)
        }}
      >
        {active.title}
        <ChevronDown />
      </button>
      {open ? (
        <div className="project-menu" id={menuId} role="menu">
          <div className="project-list">
            {sorted.map((project) => (
              <button
                key={project.id}
                type="button"
                role="menuitem"
                className={`project-item${project.id === activeId ? ' is-active' : ''}`}
                onClick={() => {
                  onSelect(project.id)
                  setOpen(false)
                  setConfirmDelete(false)
                }}
              >
                <span className="project-item-title">{project.title}</span>
                <span className="project-item-time">{relativeTime(project.updatedAt)}</span>
              </button>
            ))}
          </div>
          <div className="project-sep" />
          <button
            type="button"
            role="menuitem"
            className="project-action"
            onClick={() => {
              onNew()
              setOpen(false)
              setConfirmDelete(false)
            }}
          >
            New project
          </button>
          <button
            type="button"
            role="menuitem"
            className="project-action"
            onClick={startRename}
          >
            Rename
          </button>
          <button
            type="button"
            role="menuitem"
            className="project-action"
            onClick={() => fileRef.current?.click()}
          >
            Import
          </button>
          <button
            type="button"
            role="menuitem"
            className="project-action"
            onClick={() => {
              onExport()
              setOpen(false)
            }}
          >
            Export
          </button>
          {confirmDelete ? (
            <div className="project-confirm">
              <p>Delete “{active.title}”? This cannot be undone.</p>
              <div className="project-confirm-row">
                <button
                  type="button"
                  className="project-action"
                  onClick={() => setConfirmDelete(false)}
                >
                  Cancel
                </button>
                <button
                  type="button"
                  className="project-action is-danger"
                  onClick={() => {
                    onDelete()
                    setConfirmDelete(false)
                    setOpen(false)
                  }}
                >
                  Delete
                </button>
              </div>
            </div>
          ) : (
            <button
              type="button"
              role="menuitem"
              className="project-action is-danger"
              disabled={!canDelete}
              title={canDelete ? undefined : 'Cannot delete the last project'}
              onClick={() => {
                if (canDelete) {
                  setConfirmDelete(true)
                }
              }}
            >
              Delete
            </button>
          )}
          {importError ? <p className="project-error">{importError}</p> : null}
        </div>
      ) : null}
      <input
        ref={fileRef}
        className="file-hidden"
        type="file"
        accept="application/json,.json"
        aria-hidden="true"
        tabIndex={-1}
        onChange={onFileChange}
      />
    </div>
  )
}
