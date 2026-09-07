// Example frontend throttle for already_marked - pair with backend show-once.
// Backend already suppresses duplicates per session (app/modules/attendance/AlreadyMarkedCache.py),
// but client-side dedup provides extra protection and allows UI choices.

export type ScanResult = {
  user_id?: string
  user_name?: string
  status: "matched" | "already_marked" | "unrecognized" | "not_enrolled"
  confidence?: number
  attendance?: { time: string }
}

export class AlreadyMarkedThrottle {
  private notified = new Set<string>()
  private sessionKey: string | null = null

  setSession(programId: string, semesterId: string, subjectId: string, date: string) {
    const key = `${programId}:${semesterId}:${subjectId}:${date}`
    if (this.sessionKey !== key) {
      this.sessionKey = key
      this.notified.clear() // new class session = fresh toasts
    }
  }

  clear() { this.notified.clear(); this.sessionKey = null }

  // Returns true if should show toast for already_marked
  shouldShow(result: ScanResult): boolean {
    if (result.status !== "already_marked" || !result.user_id) return true
    if (this.notified.has(result.user_id)) return false
    this.notified.add(result.user_id)
    return true
  }
}

// Usage in scanning page (React/Vue/etc):
// const throttle = new AlreadyMarkedThrottle()
// throttle.setSession(programId, semesterId, subjectId, todayISO)
// for (const r of response.data.results) {
//   if (r.status === "already_marked" && !throttle.shouldShow(r)) continue // skip toast, maybe update inline badge
//   if (r.status === "already_marked") toast.info(`${r.user_name} already marked at ${r.attendance.time}`)
//   if (r.status === "matched") toast.success(`${r.user_name} marked present`)
// }
// // On POST /api/class-sessions/start or /end or date change -> throttle.setSession(...) or clear()

// Backend option: to never show already_marked at all, send suppress_already_marked: true
// POST /api/attendance/scan-batch { ..., suppress_already_marked: true }
// POST /api/attendance/scan-batch-from-images { ..., suppress_already_marked: true }
