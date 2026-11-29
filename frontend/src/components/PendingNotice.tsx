export function PendingNotice({ milestone }: { milestone: string }) {
  return (
    <p className="rounded border border-amber-400 bg-amber-50 p-3 text-amber-900" role="note">
      Not built yet: this screen is part of milestone {milestone}.
    </p>
  )
}
