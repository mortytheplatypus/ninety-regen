"use client";

import { Dialog } from "@base-ui/react/dialog";

import { Button } from "@/components/ui/button";

/** "Make it an Issue" from a Scorecard cell, a Rock or a To-Do: the default title is filled in and can be edited
 * first. defaultTitle null = closed. onCreate gets undefined when the title is unchanged, so the server's default applies. */
export function MakeIssueDialog({
  defaultTitle,
  description = "Edit the title if you like; it starts with the default.",
  onClose,
  onCreate,
}: {
  defaultTitle: string | null;
  description?: string;
  onClose: () => void;
  onCreate: (title: string | undefined) => void;
}) {
  return (
    <Dialog.Root open={defaultTitle !== null} onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Backdrop className="fixed inset-0 bg-black/40" />
        <Dialog.Viewport className="fixed inset-0 grid place-items-center p-4">
          <Dialog.Popup className="w-full max-w-md space-y-4 rounded-xl border bg-background p-5 shadow-lg">
            {/* Remounted per default title, so the field always starts from it. */}
            <form
              key={defaultTitle ?? "closed"}
              className="space-y-4"
              onSubmit={(e) => {
                e.preventDefault();
                const title = new FormData(e.currentTarget).get("title")?.toString().trim() ?? "";
                onCreate(title && title !== defaultTitle ? title : undefined);
              }}
            >
              <div className="space-y-1">
                <Dialog.Title className="text-base font-semibold">Make it an Issue</Dialog.Title>
                <Dialog.Description className="text-sm text-muted-foreground">{description}</Dialog.Description>
              </div>
              <input
                name="title"
                autoFocus
                required
                maxLength={200}
                defaultValue={defaultTitle ?? ""}
                aria-label="Issue title"
                className="w-full rounded-md border bg-background px-3 py-2 text-sm"
              />
              <div className="flex justify-end gap-2">
                <Dialog.Close render={<Button type="button" variant="outline" />}>Cancel</Dialog.Close>
                <Button type="submit">Create Issue</Button>
              </div>
            </form>
          </Dialog.Popup>
        </Dialog.Viewport>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
