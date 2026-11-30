import { Suspense } from "react";

import { MeetingPage } from "@/components/meeting/meeting-page";

// useParams() needs a Suspense boundary under cacheComponents.
export default function Page() {
  return (
    <Suspense>
      <MeetingPage />
    </Suspense>
  );
}
