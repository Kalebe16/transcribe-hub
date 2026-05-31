import { useRef, useState } from "react";
import { Alert, AlertDescription } from "./ui/alert";
import { Button } from "./ui/button";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "./ui/dialog";
import { Field, FieldLabel } from "./ui/field";
import { Input } from "./ui/input";

type CreateAudioDialogProps = {
  onConfirm: ({
    title,
    file,
  }: {
    title: string | null;
    file: File | null;
  }) => Promise<void>;
};

export const CreateAudioDialog = (props: CreateAudioDialogProps) => {
  const titleInput = useRef<HTMLInputElement | null>(null);
  const fileInput = useRef<HTMLInputElement | null>(null);

  const [isOpen, setIsOpen] = useState<boolean>(false);
  const [error, setError] = useState<string>("");

  return (
    <Dialog
      open={isOpen}
      onOpenChange={(open: any) => {
        setIsOpen(open);

        if (!open) {
          setError("");
        }
      }}
    >
      <DialogTrigger asChild>
        <Button className="cursor-pointer">Add</Button>
      </DialogTrigger>

      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add Audio</DialogTitle>
        </DialogHeader>

        <div className="flex flex-col gap-2">
          <Field>
            <FieldLabel htmlFor="title">Title</FieldLabel>
            <Input ref={titleInput} id="title" type="text" />
          </Field>

          <Field>
            <FieldLabel htmlFor="audio-file">Audio File</FieldLabel>
            <Input
              ref={fileInput}
              id="audio-file"
              type="file"
              accept=".mp3,.wav"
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
                    title: titleInput.current?.value || null,
                    file: fileInput.current?.files?.[0] || null,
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
