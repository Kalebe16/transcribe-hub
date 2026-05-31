import { Menu } from "lucide-react";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Input } from "@/components/ui/input";
import * as consts from "../consts";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import * as api from "../api";
import { CreateAudioDialog } from "../components/CreateAudioDialog";
import { DeleteAudioDialog } from "../components/DeleteAudioDialog";
import { UpdateAudioDialog } from "../components/UpdateAudioDialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "../components/ui/dropdown-menu";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "../components/ui/table";
import { ViewAudioTranscriptionDialog } from "../components/ViewAudioTranscriptionDialog";
import type { Audio, User, AudiosPage } from "../types";
import {
  Pagination,
  PaginationContent,
  PaginationItem,
  PaginationLink,
  PaginationNext,
  PaginationPrevious,
} from "@/components/pagination";
import { Field, FieldLabel } from "@/components/ui/field";

const HomePage = () => {
  const navigate = useNavigate();
  const [user, setUser] = useState<User | null>(null);
  const [audios, setAudios] = useState<Audio[]>([]);
  const [page, setPage] = useState<number>(0);
  const [pageSize, setPageSize] = useState<number>(10);
  const [previousPage, setPreviousPage] = useState<number | null>(null);
  const [nextPage, setNextPage] = useState<number | null>(null);
  const [search, setSearch] = useState<string>("");
  const [debouncedSearch, setDebouncedSearch] = useState<string>("");
  const [selectedOrderBy, setSelectedOrderBy] = useState<string>("newest");
  const { theme, setTheme } = useTheme();

  const onCreateAudio = async ({
    title,
    file,
  }: {
    title: string | null;
    file: File | null;
  }) => {
    let resp: Response;

    try {
      resp = await api.createAudio({ title: title, file: file });
    } catch (error) {
      console.error(error);
      if (error instanceof Error) {
        toast.error(error.message);
      } else {
        toast.error("Unexpected Error");
      }
      return;
    }

    const data = await resp.json();

    if (!resp.ok) {
      if (resp.status == 401) {
        navigate("/login");
        return;
      } else if ([409, 422].includes(resp.status)) {
        let message: string;
        if (Array.isArray(data.detail)) {
          message = data.detail
            .map((item: any) => `(${item.loc.at(-1)}) ${item.msg}`)
            .join("\n");
        } else {
          message = data.detail;
        }
        throw new Error(message ?? resp.statusText);
      }

      toast.error(data?.detail ?? resp.statusText);
      return;
    }

    loadAudios(0, pageSize);
  };

  const onUpdateAudio = async ({
    id,
    title,
  }: {
    id: number | null;
    title: string | null;
  }) => {
    let resp: Response;

    try {
      resp = await api.updateAudio({
        id: id,
        title: title,
      });
    } catch (error) {
      console.error(error);
      if (error instanceof Error) {
        toast.error(error.message);
      } else {
        toast.error("Unexpected error");
      }
      return;
    }

    const data = await resp.json().catch(() => null);

    if (!resp.ok) {
      if (resp.status == 401) {
        navigate("/login");
        return;
      } else if ([409, 422].includes(resp.status)) {
        let message: string;
        if (Array.isArray(data.detail)) {
          message = data.detail
            .map((item: any) => `(${item.loc.at(-1)}) ${item.msg}`)
            .join("\n");
        } else {
          message = data.detail;
        }
        throw new Error(message ?? resp.statusText);
      }

      toast.error(data?.detail ?? resp.statusText);
      return;
    }

    loadAudios(page, pageSize);
  };

  const onDeleteAudio = async ({ id }: { id: number }) => {
    let resp: Response;

    try {
      resp = await api.deleteAudio({ id: id });
    } catch (error) {
      console.error(error);
      if (error instanceof Error) {
        toast.error(error.message);
      } else {
        toast.error("Unexpected Error");
      }
      return;
    }

    const data = await resp.json().catch(() => null);

    if (!resp.ok) {
      if (resp.status == 401) {
        navigate("/login");
        return;
      } else if ([409, 422].includes(resp.status)) {
        let message: string;
        if (Array.isArray(data.detail)) {
          message = data.detail
            .map((item: any) => `(${item.loc.at(-1)}) ${item.msg}`)
            .join("\n");
        } else {
          message = data.detail;
        }
        throw new Error(message ?? resp.statusText);
      } else {
        if (data.detail) {
          toast.error(data.detail);
        } else {
          toast.error(resp.statusText);
        }
      }

      return;
    }

    if (previousPage !== null && audios.length == 1) {
      loadAudios(previousPage, pageSize);
    } else {
      loadAudios(page, pageSize);
    }
  };

  const onLogout = async () => {
    try {
      await api.logout();
    } finally {
      navigate("/login");
    }
  };

  const loadAudios = async (page: number, pageSize: number) => {
    let resp: Response;

    try {
      let orderBy: string = "";
      let order: string = "";
      if (selectedOrderBy == "newest") {
        orderBy = "created_at";
        order = "desc";
      } else if (selectedOrderBy == "oldest") {
        orderBy = "created_at";
        order = "asc";
      } else if (selectedOrderBy == "titleAsc") {
        orderBy = "title";
        order = "asc";
      } else if (selectedOrderBy == "titleDesc") {
        orderBy = "title";
        order = "desc";
      } else if (selectedOrderBy == "fileAsc") {
        orderBy = "file";
        order = "asc";
      } else if (selectedOrderBy == "fileDesc") {
        orderBy = "file";
        order = "desc";
      }
      resp = await api.listAudios({
        search: debouncedSearch,
        orderBy: orderBy,
        order: order,
        page: page,
        pageSize: pageSize,
      });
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
      if (resp.status == 401) {
        navigate("/login");
        return;
      }
      toast.error(resp.statusText);
      return;
    }
    const audiosPage: AudiosPage = await resp.json();
    setAudios(audiosPage.audios);
    setPage(audiosPage.page);
    setPreviousPage(audiosPage.previous_page);
    setNextPage(audiosPage.next_page);
  };

  const loadUser = async () => {
    let resp: Response;

    try {
      resp = await api.me();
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

    setUser(await resp.json());
  };

  useEffect(() => {
    const timeout = setTimeout(() => {
      setDebouncedSearch(search);
    }, 300);

    return () => clearTimeout(timeout);
  }, [search]);

  useEffect(() => {
    loadAudios(0, pageSize);
  }, [debouncedSearch, selectedOrderBy, pageSize]);

  useEffect(() => {
    loadUser();
  }, []);

  return (
    <main className="min-h-screen flex flex-col">
      <header className="h-14 border-b px-4 flex items-center justify-between">
        <h1 className="text-xl font-bold">TranscribeHub</h1>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <button className="p-2 rounded-md cursor-pointer">
              <Menu className="h-5 w-5" />
            </button>
          </DropdownMenuTrigger>

          <DropdownMenuContent align="end" className="w-56">
            <DropdownMenuLabel className="truncate">
              {user?.email}
            </DropdownMenuLabel>

            <DropdownMenuSeparator />

            <DropdownMenuItem
              className="cursor-pointer"
              onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
            >
              Toggle theme
            </DropdownMenuItem>
            <DropdownMenuItem className="cursor-pointer" onClick={onLogout}>
              Logout
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </header>
      <section className="p-8">
        <h1 className="text-xl font-bold text-center">Audios</h1>
        <div className="flex justify-between">
          <div className="flex gap-2">
            <Input
              placeholder="🔍 Search audio..."
              className="max-w-xs pl-4"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />

            <Select value={selectedOrderBy} onValueChange={setSelectedOrderBy}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>

              <SelectContent>
                <SelectItem value="newest">Newest First</SelectItem>
                <SelectItem value="oldest">Oldest First</SelectItem>
                <SelectItem value="titleAsc">Title (A-Z)</SelectItem>
                <SelectItem value="titleDesc">Title (Z-A)</SelectItem>
                <SelectItem value="fileAsc">File (A-Z)</SelectItem>
                <SelectItem value="fileDesc">File (Z-A)</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <CreateAudioDialog onConfirm={onCreateAudio} />
        </div>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Title</TableHead>
              <TableHead>File</TableHead>
              <TableHead>Created at</TableHead>
              <TableHead>Updated at</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {audios.length > 0 ? (
              audios.map((audio) => (
                <TableRow>
                  <TableCell className="font-medium">{audio.title}</TableCell>
                  <TableCell className="font-medium flex items-center gap-2">
                    <audio
                      controls
                      preload="none"
                      src={`${consts.API_URL}/audios/${audio.id}/file`}
                    />
                    {audio.original_filename}
                  </TableCell>
                  <TableCell>
                    {new Date(audio.created_at).toLocaleString()}
                  </TableCell>
                  <TableCell>
                    {new Date(audio.updated_at).toLocaleString()}
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end gap-2">
                      <ViewAudioTranscriptionDialog
                        audio={audio}
                      ></ViewAudioTranscriptionDialog>
                      <UpdateAudioDialog
                        audio={audio}
                        onConfirm={onUpdateAudio}
                      ></UpdateAudioDialog>
                      <DeleteAudioDialog
                        audio={audio}
                        onConfirm={onDeleteAudio}
                      ></DeleteAudioDialog>
                    </div>
                  </TableCell>
                </TableRow>
              ))
            ) : (
              <TableRow>
                <TableCell
                  colSpan={5}
                  className="text-center text-muted-foreground"
                >
                  No audios added
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
        <div className="flex items-center justify-center gap-4 mt-4">
          <Field orientation="horizontal" className="w-fit">
            <FieldLabel htmlFor="select-rows-per-page">
              Rows per page
            </FieldLabel>
            <Select
              value={pageSize.toString()}
              onValueChange={(value) => setPageSize(Number(value))}
            >
              <SelectTrigger className="w-20" id="select-rows-per-page">
                <SelectValue />
              </SelectTrigger>
              <SelectContent align="start">
                <SelectGroup>
                  <SelectItem value="10">10</SelectItem>
                  <SelectItem value="25">25</SelectItem>
                  <SelectItem value="50">50</SelectItem>
                  <SelectItem value="100">100</SelectItem>
                </SelectGroup>
              </SelectContent>
            </Select>
          </Field>
          <Pagination className="mx-0 w-auto">
            <PaginationContent>
              <PaginationItem>
                <PaginationPrevious
                  href="#"
                  aria-disabled={previousPage === null}
                  className={
                    previousPage === null
                      ? "pointer-events-none opacity-50"
                      : ""
                  }
                  onClick={(event) => {
                    event.preventDefault();

                    if (previousPage !== null) {
                      loadAudios(previousPage, pageSize);
                    }
                  }}
                />
              </PaginationItem>
              <PaginationItem>
                <PaginationLink href="#" isActive>
                  {page + 1}
                </PaginationLink>
              </PaginationItem>
              <PaginationItem>
                <PaginationNext
                  href="#"
                  aria-disabled={nextPage === null}
                  className={
                    nextPage === null ? "pointer-events-none opacity-50" : ""
                  }
                  onClick={(event) => {
                    event.preventDefault();

                    if (nextPage !== null) {
                      loadAudios(nextPage, pageSize);
                    }
                  }}
                />
              </PaginationItem>
            </PaginationContent>
          </Pagination>
        </div>
      </section>
    </main>
  );
};

export default HomePage;
