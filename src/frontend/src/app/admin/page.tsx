"use client";

import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import {
  BookOpen,
  Lock,
  Mail,
  Pencil,
  Plus,
  Search,
  ShieldCheck,
  Trash2,
  User,
  Users,
  X,
} from "lucide-react";
import { useAdminPortal } from "@/components/AdminPortalContext";
import {
  createAdminUser,
  deleteAdminUser,
  getAdminUsers,
  updateAdminUser,
  UserProfile,
  UserRole,
} from "@/lib/api";

function RoleLabel({ role }: { role: UserRole }) {
  if (role === "admin") {
    return (
      <span className="inline-flex px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-brand-50 text-brand-700 border border-brand-200">
        Admin
      </span>
    );
  }
  if (role === "pakar") {
    return (
      <span className="inline-flex px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-sky-50 text-sky-700 border border-sky-200">
        Pakar
      </span>
    );
  }
  return (
    <span className="inline-flex px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-slate-100 text-ink-700 border border-slate-200">
      User
    </span>
  );
}

export default function AdminAccountsPage() {
  const { adminUser, adminToken, setAdminUser, refreshTick, setIsRefreshing } =
    useAdminPortal();

  const [usersList, setUsersList] = useState<UserProfile[]>([]);
  const [roleFilter, setRoleFilter] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [bannerError, setBannerError] = useState<string | null>(null);
  const [bannerSuccess, setBannerSuccess] = useState<string | null>(null);

  // Create / Edit Modal
  const [formModalMode, setFormModalMode] = useState<"create" | "edit" | null>(null);
  const [editingUser, setEditingUser] = useState<UserProfile | null>(null);
  const [formName, setFormName] = useState("");
  const [formEmail, setFormEmail] = useState("");
  const [formPassword, setFormPassword] = useState("");
  const [formRole, setFormRole] = useState<UserRole>("pakar");
  const [formActive, setFormActive] = useState(true);
  const [formError, setFormError] = useState<string | null>(null);
  const [formSubmitting, setFormSubmitting] = useState(false);

  // Delete Confirmation Modal
  const [deletingUser, setDeletingUser] = useState<UserProfile | null>(null);
  const [deletingBusy, setDeletingBusy] = useState(false);

  const loadUsers = useCallback(async () => {
    setIsRefreshing(true);
    setBannerError(null);
    try {
      const list = await getAdminUsers(undefined, adminToken);
      setUsersList(list);
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : "Gagal memuat daftar akun.");
    } finally {
      setIsRefreshing(false);
    }
  }, [adminToken, setIsRefreshing]);

  useEffect(() => {
    void loadUsers();
  }, [loadUsers, refreshTick]);

  const filteredUsers = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return usersList.filter((u) => {
      const matchRole = roleFilter === "all" || u.role === roleFilter;
      if (!matchRole) return false;
      if (!q) return true;
      return (
        u.name.toLowerCase().includes(q) ||
        u.email.toLowerCase().includes(q) ||
        u.role.toLowerCase().includes(q)
      );
    });
  }, [usersList, roleFilter, searchQuery]);

  function openCreateModal() {
    setFormModalMode("create");
    setEditingUser(null);
    setFormName("");
    setFormEmail("");
    setFormPassword("");
    setFormRole("pakar");
    setFormActive(true);
    setFormError(null);
  }

  function openEditModal(u: UserProfile) {
    setFormModalMode("edit");
    setEditingUser(u);
    setFormName(u.name);
    setFormEmail(u.email);
    setFormPassword("");
    setFormRole(u.role);
    setFormActive(u.is_active);
    setFormError(null);
  }

  function closeFormModal() {
    setFormModalMode(null);
    setEditingUser(null);
    setFormError(null);
  }

  async function handleFormSubmit(e: FormEvent) {
    e.preventDefault();
    setFormError(null);
    setBannerError(null);
    setBannerSuccess(null);
    setFormSubmitting(true);

    try {
      if (formModalMode === "create") {
        const created = await createAdminUser(
          {
            name: formName.trim(),
            email: formEmail.trim(),
            password: formPassword,
            role: formRole,
          },
          adminToken
        );
        setBannerSuccess(`Akun ${created.name} (${created.role}) berhasil ditambahkan.`);
      } else if (formModalMode === "edit" && editingUser) {
        const isSelf = editingUser.user_id === adminUser.user_id;
        const payload: {
          name?: string;
          email?: string;
          role?: UserRole;
          is_active?: boolean;
          password?: string;
        } = {
          name: formName.trim(),
          email: formEmail.trim(),
        };
        if (!isSelf) {
          payload.role = formRole;
          payload.is_active = formActive;
        }
        if (formPassword.trim()) {
          payload.password = formPassword.trim();
        }
        const updated = await updateAdminUser(editingUser.user_id, payload, adminToken);
        if (isSelf) {
          setAdminUser(updated);
        }
        setBannerSuccess(`Akun ${updated.name} berhasil diperbarui.`);
      }
      closeFormModal();
      await loadUsers();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Gagal menyimpan data akun.");
    } finally {
      setFormSubmitting(false);
    }
  }

  async function handleConfirmDelete() {
    if (!deletingUser) return;
    setDeletingBusy(true);
    setBannerError(null);
    try {
      await deleteAdminUser(deletingUser.user_id, adminToken);
      setBannerSuccess(`Akun ${deletingUser.name} (${deletingUser.email}) berhasil dihapus.`);
      setDeletingUser(null);
      await loadUsers();
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : "Gagal menghapus akun.");
      setDeletingUser(null);
    } finally {
      setDeletingBusy(false);
    }
  }

  const totalAdmin = usersList.filter((u) => u.role === "admin").length;
  const totalPakar = usersList.filter((u) => u.role === "pakar").length;
  const totalUser = usersList.filter((u) => u.role === "user").length;

  return (
    <div className="space-y-5">
      {bannerError && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 px-4 py-2.5 text-xs font-medium text-rose-700 flex items-center justify-between gap-2">
          <span>{bannerError}</span>
          <button type="button" onClick={() => setBannerError(null)}>
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}
      {bannerSuccess && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-2.5 text-xs font-medium text-emerald-800 flex items-center justify-between gap-2">
          <span>{bannerSuccess}</span>
          <button type="button" onClick={() => setBannerSuccess(null)}>
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Summary Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
        <div className="rounded-2xl bg-white border border-slate-200/80 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-ink-500">
            <span>Total Akun</span>
            <Users className="w-4 h-4 text-ink-400" />
          </div>
          <p className="text-2xl font-bold text-ink-900 mt-1.5 tabular-nums">
            {usersList.length}
          </p>
        </div>
        <div className="rounded-2xl bg-white border border-slate-200/80 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-ink-500">
            <span>Admin</span>
            <ShieldCheck className="w-4 h-4 text-brand-600" />
          </div>
          <p className="text-2xl font-bold text-brand-700 mt-1.5 tabular-nums">
            {totalAdmin}
          </p>
        </div>
        <div className="rounded-2xl bg-white border border-slate-200/80 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-ink-500">
            <span>Pakar</span>
            <BookOpen className="w-4 h-4 text-sky-600" />
          </div>
          <p className="text-2xl font-bold text-sky-700 mt-1.5 tabular-nums">
            {totalPakar}
          </p>
        </div>
        <div className="rounded-2xl bg-white border border-slate-200/80 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-ink-500">
            <span>User</span>
            <User className="w-4 h-4 text-slate-400" />
          </div>
          <p className="text-2xl font-bold text-ink-700 mt-1.5 tabular-nums">
            {totalUser}
          </p>
        </div>
      </div>

      {/* Toolbar: Search + Filter + Create Button */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex flex-1 flex-wrap items-center gap-2">
          <div className="relative flex-1 min-w-[200px] max-w-sm">
            <Search className="w-4 h-4 text-ink-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Cari nama atau email..."
              className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 bg-white text-xs text-ink-900 focus:border-brand-500 focus:ring-2 focus:ring-brand-50 outline-none"
            />
          </div>

          <div className="flex items-center gap-1">
            {["all", "admin", "pakar", "user"].map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => setRoleFilter(r)}
                className={`px-3 py-1.5 rounded-full text-xs font-semibold capitalize transition ${
                  roleFilter === r
                    ? "bg-brand-600 text-white"
                    : "bg-white border border-slate-200 text-ink-600 hover:bg-brand-50 hover:text-brand-700"
                }`}
              >
                {r === "all" ? "Semua" : r}
              </button>
            ))}
          </div>
        </div>

        <button
          type="button"
          onClick={openCreateModal}
          className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold shadow-xs transition shrink-0"
        >
          <Plus className="w-4 h-4" />
          <span>Tambah Akun</span>
        </button>
      </div>

      {/* CRUD Table */}
      <div className="rounded-2xl bg-white border border-slate-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50/90 text-ink-500 border-b border-slate-200">
              <tr>
                <th className="px-5 py-3.5 font-semibold">Akun</th>
                <th className="px-4 py-3.5 font-semibold">Role</th>
                <th className="px-4 py-3.5 font-semibold">Status</th>
                <th className="px-4 py-3.5 font-semibold hidden sm:table-cell">
                  Terdaftar
                </th>
                <th className="px-5 py-3.5 font-semibold text-right">Aksi</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredUsers.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-5 py-10 text-center text-ink-400">
                    Tidak ada akun yang cocok dengan filter saat ini.
                  </td>
                </tr>
              ) : (
                filteredUsers.map((u) => {
                  const isSelf = u.user_id === adminUser.user_id;
                  return (
                    <tr key={u.user_id} className="hover:bg-slate-50/60 transition">
                      <td className="px-5 py-3.5">
                        <div className="flex items-center gap-3">
                          <div className="w-8 h-8 rounded-full bg-brand-50 text-brand-700 border border-brand-200/80 text-xs font-bold flex items-center justify-center shrink-0">
                            {u.name.slice(0, 1).toUpperCase()}
                          </div>
                          <div className="min-w-0">
                            <p className="font-semibold text-ink-900 truncate">
                              {u.name}{" "}
                              {isSelf && (
                                <span className="text-[11px] font-medium text-brand-600">
                                  (Anda)
                                </span>
                              )}
                            </p>
                            <p className="text-[11.5px] text-ink-500 truncate">
                              {u.email}
                            </p>
                          </div>
                        </div>
                      </td>
                      <td className="px-4 py-3.5">
                        <RoleLabel role={u.role} />
                      </td>
                      <td className="px-4 py-3.5">
                        <span
                          className={`inline-flex items-center gap-1.5 text-xs font-medium ${
                            u.is_active ? "text-emerald-700" : "text-ink-400"
                          }`}
                        >
                          <span
                            className={`w-1.5 h-1.5 rounded-full ${
                              u.is_active ? "bg-emerald-500" : "bg-slate-300"
                            }`}
                          />
                          {u.is_active ? "Aktif" : "Nonaktif"}
                        </span>
                      </td>
                      <td className="px-4 py-3.5 text-ink-500 hidden sm:table-cell">
                        {new Date(u.created_at).toLocaleDateString("id-ID", {
                          day: "numeric",
                          month: "short",
                          year: "numeric",
                        })}
                      </td>
                      <td className="px-5 py-3.5 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => openEditModal(u)}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-brand-50 hover:border-brand-200 hover:text-brand-700 text-ink-700 font-medium transition"
                          >
                            <Pencil className="w-3.5 h-3.5" />
                            <span>Edit</span>
                          </button>
                          <button
                            type="button"
                            disabled={isSelf}
                            onClick={() => setDeletingUser(u)}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-rose-50 hover:border-rose-200 hover:text-rose-700 disabled:opacity-35 text-ink-600 font-medium transition"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                            <span>Hapus</span>
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* CREATE / EDIT USER MODAL */}
      {formModalMode && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs">
          <div className="w-full max-w-md rounded-3xl bg-white border border-slate-200 shadow-2xl p-6 relative view-enter">
            <button
              type="button"
              onClick={closeFormModal}
              className="absolute top-4 right-4 w-8 h-8 rounded-full flex items-center justify-center text-ink-400 hover:bg-slate-100 hover:text-ink-800"
              aria-label="Tutup"
            >
              <X className="w-4 h-4" />
            </button>

            <h2 className="text-base font-bold text-ink-900 mb-1">
              {formModalMode === "create" ? "Tambah Akun Baru" : "Edit Akun"}
            </h2>
            <p className="text-xs text-ink-500 mb-5">
              {formModalMode === "create"
                ? "Buat akun baru untuk peran Admin, Pakar, atau User."
                : "Perbarui detail akun. Kosongkan kata sandi jika tidak ingin diubah."}
            </p>

            <form onSubmit={handleFormSubmit} className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-ink-700 mb-1">
                  Nama Lengkap
                </label>
                <div className="relative">
                  <User className="w-4 h-4 text-ink-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    required
                    minLength={2}
                    value={formName}
                    onChange={(e) => setFormName(e.target.value)}
                    placeholder="Contoh: Ustadz Ahmad"
                    className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 bg-slate-50/70 text-sm focus:bg-white focus:border-brand-500 outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-ink-700 mb-1">
                  Email
                </label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-ink-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="email"
                    required
                    value={formEmail}
                    onChange={(e) => setFormEmail(e.target.value)}
                    placeholder="email@wafiq.ai"
                    className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 bg-slate-50/70 text-sm focus:bg-white focus:border-brand-500 outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-ink-700 mb-1">
                  {formModalMode === "create"
                    ? "Kata Sandi"
                    : "Kata Sandi Baru (Opsional)"}
                </label>
                <div className="relative">
                  <Lock className="w-4 h-4 text-ink-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="password"
                    required={formModalMode === "create"}
                    minLength={formModalMode === "create" ? 6 : undefined}
                    value={formPassword}
                    onChange={(e) => setFormPassword(e.target.value)}
                    placeholder={
                      formModalMode === "create"
                        ? "Minimal 6 karakter"
                        : "Biarkan kosong jika tetap"
                    }
                    className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 bg-slate-50/70 text-sm focus:bg-white focus:border-brand-500 outline-none"
                  />
                </div>
              </div>

              {editingUser?.user_id !== adminUser.user_id && (
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-ink-700 mb-1">
                      Role
                    </label>
                    <select
                      value={formRole}
                      onChange={(e) => setFormRole(e.target.value as UserRole)}
                      className="w-full px-3 py-2 rounded-xl border border-slate-200 bg-white text-sm font-medium outline-none focus:border-brand-500"
                    >
                      <option value="pakar">Pakar</option>
                      <option value="admin">Admin</option>
                      <option value="user">User</option>
                    </select>
                  </div>

                  {formModalMode === "edit" && (
                    <div>
                      <label className="block text-xs font-semibold text-ink-700 mb-1">
                        Status Akun
                      </label>
                      <select
                        value={formActive ? "active" : "inactive"}
                        onChange={(e) => setFormActive(e.target.value === "active")}
                        className="w-full px-3 py-2 rounded-xl border border-slate-200 bg-white text-sm font-medium outline-none focus:border-brand-500"
                      >
                        <option value="active">Aktif</option>
                        <option value="inactive">Nonaktif</option>
                      </select>
                    </div>
                  )}
                </div>
              )}

              {formError && (
                <div className="rounded-xl bg-rose-50 border border-rose-200 px-3 py-2 text-xs font-medium text-rose-700">
                  {formError}
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={closeFormModal}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-ink-600 hover:bg-slate-50"
                >
                  Batal
                </button>
                <button
                  type="submit"
                  disabled={formSubmitting}
                  className="px-4 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white text-xs font-semibold transition"
                >
                  {formSubmitting
                    ? "Menyimpan..."
                    : formModalMode === "create"
                    ? "Simpan Akun"
                    : "Perbarui Akun"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* DELETE CONFIRMATION MODAL */}
      {deletingUser && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs">
          <div className="w-full max-w-sm rounded-3xl bg-white border border-slate-200 shadow-2xl p-6 view-enter">
            <h2 className="text-base font-bold text-ink-900">Hapus Akun?</h2>
            <p className="text-xs text-ink-600 mt-2 leading-relaxed">
              Akun <strong>{deletingUser.name}</strong> ({deletingUser.email}) beserta seluruh
              sesi login dan riwayat chat-nya akan dihapus permanen.
            </p>
            <div className="flex justify-end gap-2 mt-5">
              <button
                type="button"
                onClick={() => setDeletingUser(null)}
                className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-ink-600 hover:bg-slate-50"
              >
                Batal
              </button>
              <button
                type="button"
                disabled={deletingBusy}
                onClick={() => void handleConfirmDelete()}
                className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 disabled:opacity-60 text-white text-xs font-semibold transition"
              >
                {deletingBusy ? "Menghapus..." : "Ya, Hapus"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
