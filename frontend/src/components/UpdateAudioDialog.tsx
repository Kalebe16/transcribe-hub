import { useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import type { Audio } from "../types";
import { Alert, AlertDescription } from "./ui/alert";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "./ui/dialog";
import { Field, FieldLabel } from "./ui/field";
import { Input } from "./ui/input";

type UpdateAudioDialogProps = {
  audio: Audio;
  onConfirm: ({
    id,
    title,
  }: {
    id: number | null;
    title: string | null;
  }) => Promise<void>;
};

const UpdateAudioDialog = (props: UpdateAudioDialogProps) => {
  const titleInput = useRef<HTMLInputElement | null>(null);

  const [isOpen, setIsOpen] = useState<boolean>(false);
  const [error, setError] = useState<string>("");

  return (
    <Dialog
      open={isOpen}
      onOpenChange={(open) => {
        setIsOpen(open);

        if (!open) {
          setError("");
        }
      }}
    >
      <DialogTrigger asChild>
        <Button className="cursor-pointer" variant="outline" size="sm">
          Edit
        </Button>
      </DialogTrigger>

      <DialogContent>
        <DialogHeader>
          <DialogTitle>Edit audio</DialogTitle>
        </DialogHeader>

        <div className="flex flex-col gap-2">
          <Field>
            <FieldLabel htmlFor="title">Title</FieldLabel>

            <Input
              ref={titleInput}
              id="title"
              type="text"
              defaultValue={props.audio.title}
            />
          </Field>

          {error && (
            <Alert variant="destructive">
              <AlertDescription className="whitespace-pre-line">
                {error}
              </AlertDescription>
            </Alert>
          )}

          <div className="flex justify-end gap-2">
            <Button
              className="cursor-pointer"
              variant="outline"
              onClick={() => setIsOpen(false)}
            >
              Cancel
            </Button>

            <Button
              className="cursor-pointer"
              onClick={async () => {
                try {
                  await props.onConfirm({
                    id: props.audio.id,
                    title: titleInput.current?.value || null,
                  });

                  setIsOpen(false);
                } catch (error) {
                  if (error instanceof Error) {
                    setError(error.message);
                  }
                }
              }}
            >
              Confirm
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export { UpdateAudioDialog };
