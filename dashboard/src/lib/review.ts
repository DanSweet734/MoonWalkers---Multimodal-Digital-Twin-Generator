/**
 * What the agent asks the person to review before it generates (decision 0044): each video's
 * contact sheet, the frames proposed from a track and the tracks, then the cut-outs. In the
 * agent's first build from video (`haas/tm1@v10`, 2026-12-02) the person was asked to review
 * frame picks and was never shown them or the cut-outs (the video plan, tool gaps 1 and 2).
 */

import type { ReviewSheet, Source } from '../api/types.gen.ts'

export interface ReviewGroup {
  title: string
  sheets: ReviewSheet[]
}

/** The sheets grouped under each video, in the videos' order, then the cut-outs. A sheet of a
 * video the job no longer lists is grouped under its source id. */
export function reviewGroups(
  sheets: readonly ReviewSheet[],
  videos: readonly Source[],
): ReviewGroup[] {
  const groups: ReviewGroup[] = []
  const named = new Map(videos.map((v) => [v.source_id, v.uri.split('/').pop() ?? v.source_id]))
  const ids = [...new Set(sheets.flatMap((s) => (s.video ? [s.video] : [])))]
  ids.sort((a, b) => order(a, videos) - order(b, videos))
  for (const id of ids) {
    groups.push({ title: named.get(id) ?? id, sheets: sheets.filter((s) => s.video === id) })
  }
  const rest = sheets.filter((s) => !s.video)
  if (rest.length > 0) groups.push({ title: 'Cut-outs', sheets: rest })
  return groups
}

function order(id: string, videos: readonly Source[]): number {
  const i = videos.findIndex((v) => v.source_id === id)
  return i === -1 ? videos.length : i
}

/** A file's URL that changes when the file is rewritten, so the browser shows the new one: the
 * agent overwrites its sheets as it works. */
export function versionedUrl(url: string, version: string): string {
  return `${url}?v=${encodeURIComponent(version)}`
}

/** What a sheet shows, in a line, for the person reviewing it. */
export const REVIEW_HINTS: Record<ReviewSheet['kind'], string> = {
  frames: 'Every few frames of the video, with each frame’s time and sharpness.',
  picks: 'The frames the agent proposes to use as photos, one per stretch of the video.',
  track: 'The machine’s outline carried through the video: check it stays on the machine.',
  cutouts: 'Each photo as the 3D generator gets it: check nothing in front is kept and nothing of the machine is lost.',
}
