import { Suspense } from "react";

import { TeamPage } from "@/components/team/team-page";

// useParams() needs a Suspense boundary under cacheComponents.
export default function Page() {
  return (
    <Suspense>
      <TeamPage />
    </Suspense>
  );
}
