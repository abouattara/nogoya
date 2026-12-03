"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { useAuth } from "@/components/providers/AuthProvider";
import { ApiError, apiFetch } from "@/lib/client-api";
import type { Me } from "@/lib/types";

const UNEXPECTED = "Le compte n'a pas pu être supprimé. Réessayez dans un instant.";

/**
 * Supprimer son compte, depuis le site comme depuis l'application.
 *
 * Replié par défaut : c'est un geste rare, qui ne doit pas se faire d'un
 * clic égaré. Le mot de passe est redemandé, et le serveur supprime le
 * compte du jeton — jamais un identifiant lu dans la requête.
 *
 * Un compte d'équipe ne voit pas la section : il se gère depuis
 * l'administration, et l'API refuserait de toute façon.
 */
export function DeleteAccountSection() {
  const { data: me } = useQuery({
    queryKey: ["me"],
    queryFn: () => apiFetch<Me>("/api/v1/auth/me/"),
  });
  const { logout } = useAuth();
  const queryClient = useQueryClient();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [password, setPassword] = useState("");
  const [understood, setUnderstood] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!me || me.is_staff) return null;

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!password) {
      setError("Mot de passe requis.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await apiFetch<void>("/api/v1/auth/delete-account/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password }),
      });
    } catch (err) {
      const body = err instanceof ApiError ? (err.body as Record<string, unknown> | null) : null;
      const field = Array.isArray(body?.password) ? (body.password as string[]).join(" ") : null;
      const detail = typeof body?.detail === "string" ? body.detail : null;
      setError(field ?? detail ?? UNEXPECTED);
      setBusy(false);
      return;
    }
    // Le compte n'existe plus : on referme la session de ce navigateur et on
    // oublie tout ce qui avait été chargé pour lui.
    await logout().catch(() => undefined);
    queryClient.clear();
    router.replace("/suppression-compte?fait=1");
  }

  return (
    <section className="mt-10 rounded-xl border border-border p-6">
      <h2 className="text-lg font-semibold">Supprimer mon compte</h2>
      {!open ? (
        <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-foreground-muted">
            Votre profil, vos annonces, vos conversations et vos demandes seront effacés définitivement.
          </p>
          {/* Un lien discret, pas un bouton plein : le geste doit se trouver,
              pas s'imposer. Couleurs explicites, fond et texte. */}
          <button
            type="button"
            onClick={() => setOpen(true)}
            className="rounded-lg border border-danger-bg bg-surface px-3 py-1.5 text-sm font-medium text-danger-fg hover:bg-danger-bg"
          >
            Supprimer mon compte…
          </button>
        </div>
      ) : (
        <form onSubmit={submit} className="mt-3 flex flex-col gap-4" noValidate>
          <p className="rounded-lg bg-danger-bg px-4 py-3 text-sm font-medium text-danger-fg">
            La suppression est définitive. Elle ne peut pas être annulée.
          </p>
          <ul className="list-disc pl-5 text-sm">
            <li>Votre profil : nom, numéro de téléphone, photo.</li>
            {me.role === "supplier" && <li>Toutes vos annonces et leurs photos.</li>}
            <li>Vos conversations, avec leurs photos et vocaux.</li>
            <li>Vos demandes, vos favoris et vos notifications.</li>
          </ul>
          <Input
            label="Votre mot de passe, pour confirmer"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={error ?? undefined}
          />
          <label className="flex items-start gap-2 text-sm">
            <input
              type="checkbox"
              checked={understood}
              onChange={(e) => setUnderstood(e.target.checked)}
              className="mt-0.5"
            />
            <span>J&apos;ai compris que tout sera effacé définitivement.</span>
          </label>
          <div className="flex flex-wrap gap-2">
            <Button type="submit" variant="danger" disabled={busy || !understood}>
              {busy ? "Suppression…" : "Supprimer définitivement mon compte"}
            </Button>
            <Button
              type="button"
              variant="secondary"
              disabled={busy}
              onClick={() => {
                setOpen(false);
                setPassword("");
                setUnderstood(false);
                setError(null);
              }}
            >
              Garder mon compte
            </Button>
          </div>
        </form>
      )}
    </section>
  );
}
