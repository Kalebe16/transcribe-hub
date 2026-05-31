import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import * as api from "../api";
import type { Audio } from "../types";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "./ui/dialog";

type ViewAudioTranscriptionDialogProps = {
  audio: Audio;
};

const ViewAudioTranscriptionDialog = (
  props: ViewAudioTranscriptionDialogProps,
) => {
  const navigate = useNavigate();
  const [isOpen, setIsOpen] = useState<boolean>(false);
  const [isReloading, setIsReloading] = useState<boolean>(false);
  const [transcription, setTranscription] = useState<string>("");

  const onReload = async () => {
    setIsReloading(true);
    await loadTranscription();
    setTimeout(() => {
      setIsReloading(false);
    }, 5000);
  };

  const loadTranscription = async () => {
    let resp: Response;

    try {
      resp = await api.getAudioById({ id: props.audio.id });
    } catch (error) {
      console.error(error);
      if (error instanceof Error) {
        toast.error(error.message);
      } else {
        toast.error("Unexpected Error");
      }
      return;
    }

    if (!resp.ok) {
      if (resp.status === 401) {
        navigate("/login");
        return;
      }

      toast.error(resp.statusText);
      return;
    }

    const audio: Audio = await resp.json();
    setTranscription(audio.transcription);
  };

  return (
    <Dialog
      open={isOpen}
      onOpenChange={(open) => {
        setIsOpen(open);

        if (open) {
          loadTranscription();
        } else {
          setTranscription("");
        }
      }}
    >
      <DialogTrigger asChild>
        <Button className="cursor-pointer" variant="outline" size="sm">
          View Transcription
        </Button>
      </DialogTrigger>

      <DialogContent className="!max-w-4xl">
        <DialogHeader>
          <DialogTitle>Audio Transcription</DialogTitle>
        </DialogHeader>

        <div className="flex flex-col gap-2">
          {transcription ? (
            <Textarea value={transcription} readOnly />
          ) : (
            <p className="text-center text-muted-foreground">
              The transcription is still being processed.
              <Button
                variant="default"
                className="h-auto ml-1 cursor-pointer"
                onClick={onReload}
                disabled={isReloading}
              >
                {isReloading ? "Loading..." : "Reload"}
              </Button>
            </p>
          )}

          <div className="flex justify-end">
            <Button
              className="cursor-pointer"
              variant="outline"
              onClick={() => setIsOpen(false)}
            >
              Close
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export { ViewAudioTranscriptionDialog };
