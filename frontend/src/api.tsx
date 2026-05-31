import * as consts from "./consts";

type RegisterPayload = {
  email: string | null;
  password: string | null;
};

type LoginPayload = {
  email: string | null;
  password: string | null;
};

type CreateAudioPayload = {
  title: string | null;
  file: File | null;
};

type GetAudioByIdPayload = {
  id: number | null;
};

type ListAudiosPayload = {
  search: string | null;
  orderBy: string | null;
  order: string | null;
  page: number | null;
  pageSize: number | null;
};

type UpdateAudioPayload = {
  id: number | null;
  title: string | null;
};

type DeleteAudioPayload = {
  id: number | null;
};

const fetchWithAutoRefresh = async (req: Request) => {
  let resp = await fetch(req.clone());

  if (resp.status == 401) {
    const refreshResp = await refresh();

    if (refreshResp.ok) {
      resp = await fetch(req.clone());
    }
  }

  return resp;
};

const register = async ({ email, password }: RegisterPayload) => {
  const resp = await fetch(`${consts.API_URL}/auth/register`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      email: email,
      password: password,
    }),
  });
  return resp;
};

const login = async ({ email, password }: LoginPayload) => {
  const resp = await fetch(`${consts.API_URL}/auth/login`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      email: email,
      password: password,
    }),
  });
  return resp;
};

const refresh = async () => {
  const resp = await fetch(`${consts.API_URL}/auth/refresh`, {
    method: "POST",
    credentials: "include",
  });
  return resp;
};

const logout = async () => {
  const req = new Request(`${consts.API_URL}/auth/logout`, {
    method: "GET",
    credentials: "include",
  });
  const resp = await fetchWithAutoRefresh(req);
  return resp;
};

const me = async () => {
  const req = new Request(`${consts.API_URL}/auth/me`, {
    method: "GET",
    credentials: "include",
  });
  const resp = await fetchWithAutoRefresh(req);
  return resp;
};

const getAudioById = async ({ id }: GetAudioByIdPayload) => {
  const req = new Request(`${consts.API_URL}/audios/${id}`, {
    method: "GET",
    credentials: "include",
  });
  const resp = await fetchWithAutoRefresh(req);
  return resp;
};

const listAudios = async ({
  search,
  orderBy,
  order,
  page,
  pageSize,
}: ListAudiosPayload) => {
  const queryParams = new URLSearchParams();
  if (search) {
    queryParams.set("search", search);
  }
  if (orderBy) {
    queryParams.set("order_by", orderBy);
  }
  if (order) {
    queryParams.set("order", order);
  }
  if (page) {
    queryParams.set("page", page.toString());
  }
  if (pageSize) {
    queryParams.set("page_size", pageSize.toString());
  }
  const req = new Request(
    `${consts.API_URL}/audios?${queryParams.toString()}`,
    {
      method: "GET",
      credentials: "include",
    },
  );
  const resp = await fetchWithAutoRefresh(req);
  return resp;
};

const createAudio = async ({ title, file }: CreateAudioPayload) => {
  const formData = new FormData();
  if (title) formData.set("title", title);
  if (file) formData.set("file", file);
  const req = new Request(`${consts.API_URL}/audios`, {
    method: "POST",
    credentials: "include",
    body: formData,
  });
  const resp = await fetchWithAutoRefresh(req);
  return resp;
};

const updateAudio = async ({ id, title }: UpdateAudioPayload) => {
  const req = new Request(`${consts.API_URL}/audios/${id}`, {
    method: "PUT",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      title: title,
    }),
  });
  const resp = await fetchWithAutoRefresh(req);
  return resp;
};

const deleteAudio = async ({ id }: DeleteAudioPayload) => {
  const req = new Request(`${consts.API_URL}/audios/${id}`, {
    method: "DELETE",
    credentials: "include",
  });
  const resp = await fetchWithAutoRefresh(req);
  return resp;
};

export {
  createAudio,
  deleteAudio,
  getAudioById,
  listAudios,
  login,
  logout,
  me,
  refresh,
  register,
  updateAudio,
};
