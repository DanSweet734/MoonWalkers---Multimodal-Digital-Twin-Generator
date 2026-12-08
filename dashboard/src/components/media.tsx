import type { JobPhoto, ProposedFrame, ReviewSheet, RunFile, Source } from '../api/types.gen.ts'
import { fileUrl, formatTime, frameText } from '../lib/format.ts'
import {
  pickFit,
  pickTaken,
  pickTitle,
  REVIEW_HINTS,
  reviewGroups,
  versionedUrl,
} from '../lib/review.ts'
import { photoUseText, viewText } from '../lib/views.ts'
import { cutoutSummary } from '../lib/cutout.ts'

/** Rendered views and screenshots; each opens full size in a new tab. */
export function Gallery({ images }: { images: RunFile[] }) {
  if (images.length === 0) return <p className="muted">No images yet.</p>
  return (
    <ul className="gallery">
      {images.map((image) => (
        <li key={image.path}>
          <figure>
            <a href={fileUrl(image.path)} target="_blank" rel="noreferrer">
              <img src={fileUrl(image.path)} alt={image.label} loading="lazy" />
            </a>
            <figcaption>{image.label}</figcaption>
          </figure>
        </li>
      ))}
    </ul>
  )
}

/** The job's input photo, with where it came from. */
export function Photo({ photo }: { photo: Source }) {
  return (
    <figure className="photo">
      <a href={fileUrl(photo.uri)} target="_blank" rel="noreferrer">
        <img src={fileUrl(photo.uri)} alt={photo.title ?? 'The input photo'} />
      </a>
      <figcaption>
        {photo.title ?? photo.uri}
        {photo.license_note ? ` · ${photo.license_note}` : ''}
      </figcaption>
    </figure>
  )
}

/** The sheets the agent made for the person to review (decision 0044), grouped by video, each
 * with when it was last written; they open full size in a new tab. The frames the agent proposes
 * come first, one by one, each marked when a photo was taken from it. */
export function ReviewSheets({
  sheets,
  videos,
  picks = [],
}: {
  sheets: ReviewSheet[]
  videos: Source[]
  picks?: ProposedFrame[]
}) {
  return (
    <>
      {reviewGroups(sheets, videos, picks).map((group) => (
        <div key={group.title}>
          <h3>{group.title}</h3>
          {group.picks.length > 0 ? <ProposedFrames picks={group.picks} /> : null}
          <ul className="gallery review">
            {group.sheets.map((sheet) => {
              const url = versionedUrl(fileUrl(sheet.path), sheet.made_at)
              return (
                <li key={sheet.path}>
                  <figure>
                    <a href={url} target="_blank" rel="noreferrer">
                      <img src={url} alt={`${sheet.label}: ${REVIEW_HINTS[sheet.kind]}`} loading="lazy" />
                    </a>
                    <figcaption>
                      <strong>{sheet.label}</strong>
                      {sheet.detail ? <>, {sheet.detail}</> : null}
                      <br />
                      <span className="small">{REVIEW_HINTS[sheet.kind]}</span>
                      <br />
                      <span className="muted small">Made {formatTime(sheet.made_at)}</span>
                    </figcaption>
                  </figure>
                </li>
              )
            })}
          </ul>
        </div>
      ))}
    </>
  )
}

/** The frames the agent proposes from a video, each on its own card (decision 0044). */
function ProposedFrames({ picks }: { picks: ProposedFrame[] }) {
  const made = picks[0]?.made_at
  return (
    <>
      <p className="small">
        <strong>Frames the agent proposes</strong>, numbered as it names them in its question
        {made ? <span className="muted">, made {formatTime(made)}</span> : null}. A frame
        marked taken is one of the photos below.
      </p>
      <ul className="gallery picks">
        {picks.map((pick, i) => {
          const url = pick.image ? versionedUrl(fileUrl(pick.image), pick.made_at) : null
          return (
            <li key={`${pick.number ?? 'none'}-${i}`} className={pick.taken_as ? 'taken' : undefined}>
              <figure>
                {url ? (
                  <a href={url} target="_blank" rel="noreferrer">
                    <img src={url} alt={`Proposed frame ${pickTitle(pick)}`} loading="lazy" />
                  </a>
                ) : null}
                <figcaption>
                  <strong>{pickTitle(pick)}</strong>
                  <br />
                  <span className="small">{pickFit(pick)}</span>
                  <br />
                  <span className={pick.taken_as ? 'small' : 'small muted'}>
                    {pick.taken_as ? '✓ ' : ''}
                    {pickTaken(pick)}
                  </span>
                </figcaption>
              </figure>
            </li>
          )
        })}
      </ul>
    </>
  )
}

/** A photo with what its last cut-out preview left out dimmed (decisions 0041, 0044). */
function CutoutShown({ photo, version }: { photo: JobPhoto; version: string }) {
  const url = fileUrl(photo.source.uri)
  return (
    <div className="cutout-thumb">
      <img src={url} alt={`The ${viewText(photo.view)} photo, cut out`} loading="lazy" />
      {photo.mask ? (
        <img
          className="kept"
          src={url}
          alt=""
          aria-hidden="true"
          loading="lazy"
          style={{
            maskImage: `url("${versionedUrl(fileUrl(photo.mask), version)}")`,
            maskMode: 'luminance',
            maskSize: '100% 100%',
          }}
        />
      ) : null}
    </div>
  )
}

/** A job's photos with where each was taken and what it is used for (decision 0022): those
 * the 3D generator gets first, then the evidence. A photo the last cut-out preview showed is
 * drawn with what the cut-out leaves out dimmed (decision 0044). With `onEdit`, each photo the
 * generator gets says how it is cut out and opens the cut-out editor (decision 0041). */
export function PhotoList({
  photos,
  onEdit,
  version = '',
}: {
  photos: JobPhoto[]
  onEdit?: (photo: JobPhoto) => void
  /** changes when the run folder does, so a new preview's masks are fetched again */
  version?: string
}) {
  const ordered = [
    ...photos.filter((p) => p.use === 'generator'),
    ...photos.filter((p) => p.use === 'evidence'),
  ]
  return (
    <ul className="gallery">
      {ordered.map((photo) => {
        const { source, view, use } = photo
        return (
          <li key={source.source_id}>
            <figure>
              <a href={fileUrl(source.uri)} target="_blank" rel="noreferrer">
                {photo.mask ? (
                  <CutoutShown photo={photo} version={version} />
                ) : (
                  <img
                    src={fileUrl(source.uri)}
                    alt={source.title ?? 'An input photo'}
                    loading="lazy"
                  />
                )}
              </a>
              <figcaption>
                <strong>{viewText(view)}</strong> · {photoUseText(use)}
                <br />
                {photo.mask ? (
                  <>
                    <span className="small">
                      Dimmed: what the cut-out leaves out
                      {photo.preview === 'stale' ? ' (a preview before the latest changes)' : ''}.
                    </span>
                    <br />
                  </>
                ) : use === 'generator' ? (
                  <>
                    <span className="small muted">No cut-out preview has shown this photo yet.</span>
                    <br />
                  </>
                ) : null}
                {photo.frame ? (
                  <>
                    {frameText(photo.frame)}
                    <br />
                  </>
                ) : null}
                {source.title ?? source.uri}
                {source.license_note ? ` · ${source.license_note}` : ''}
                {onEdit && use === 'generator' ? (
                  <>
                    <br />
                    <span className="small">{cutoutSummary(photo)}</span>{' '}
                    <button type="button" className="link" onClick={() => onEdit(photo)}>
                      {view ? 'Edit the cut-out' : 'See the cut-out'}
                    </button>
                  </>
                ) : null}
              </figcaption>
            </figure>
          </li>
        )
      })}
    </ul>
  )
}

const KIND_LABELS: Record<RunFile['kind'], string> = {
  usd: 'Twin',
  check: 'Isaac Sim check files',
  notes: 'Run notes',
  record: 'Records (JSON)',
  mesh: 'Meshes',
  log: 'Logs',
  image: 'Images',
}

/** The run folder's files, grouped by kind. USD files and meshes download; the rest open. */
export function FileList({ files }: { files: RunFile[] }) {
  if (files.length === 0) return <p className="muted">No files yet.</p>
  const kinds = [...new Set(files.map((f) => f.kind))]
  return (
    <dl className="files">
      {kinds.map((kind) => (
        <div key={kind}>
          <dt>{KIND_LABELS[kind]}</dt>
          <dd>
            <ul>
              {files
                .filter((f) => f.kind === kind)
                .map((f) => (
                  <li key={f.path}>
                    <a href={fileUrl(f.path)} target="_blank" rel="noreferrer">
                      {f.label}
                    </a>
                  </li>
                ))}
            </ul>
          </dd>
        </div>
      ))}
    </dl>
  )
}
