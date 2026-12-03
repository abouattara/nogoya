import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Supprimer votre compte",
  description:
    "Comment supprimer votre compte BINOGOYA, depuis l'application ou le site, et ce qui est effacé.",
};

/**
 * La page publique de suppression de compte.
 *
 * Google Play et l'App Store demandent une adresse, lisible sans
 * application et sans compte, qui explique comment supprimer le sien et
 * ce qui en reste. C'est celle-ci. Elle sert aussi de page d'arrivée
 * après une suppression faite depuis le site (`?fait=1`).
 */
export default async function DeleteAccountInfoPage({
  searchParams,
}: {
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}) {
  const done = (await searchParams).fait === "1";

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      {done && (
        <p className="mb-8 rounded-lg bg-success-bg px-4 py-3 text-sm font-medium text-success-fg" role="status">
          Votre compte a été supprimé. Merci d&apos;avoir utilisé BINOGOYA.
        </p>
      )}
      <h1 className="text-3xl font-bold tracking-tight">Supprimer votre compte BINOGOYA</h1>
      <p className="mt-3 text-foreground-muted">
        Vous pouvez supprimer votre compte à tout moment, vous-même, sans avoir à le demander.
        La suppression est immédiate et définitive.
      </p>

      <h2 className="mt-10 text-xl font-semibold">Depuis l&apos;application</h2>
      <ol className="mt-3 list-decimal space-y-1 pl-5">
        <li>Ouvrez l&apos;onglet <strong>Compte</strong>.</li>
        <li>Touchez <strong>Supprimer mon compte</strong>, sous « Se déconnecter ».</li>
        <li>Saisissez votre mot de passe, cochez la confirmation, puis touchez <strong>Supprimer définitivement mon compte</strong>.</li>
      </ol>

      <h2 className="mt-8 text-xl font-semibold">Depuis le site</h2>
      <ol className="mt-3 list-decimal space-y-1 pl-5">
        <li>
          Connectez-vous, puis ouvrez{" "}
          <Link href="/compte" className="text-brand-dark underline underline-offset-2">
            Mon compte
          </Link>
          .
        </li>
        <li>En bas de la page, choisissez <strong>Supprimer mon compte</strong>.</li>
        <li>Saisissez votre mot de passe, cochez la confirmation, puis validez.</li>
      </ol>

      <h2 className="mt-8 text-xl font-semibold">Ce qui est effacé</h2>
      <ul className="mt-3 list-disc space-y-1 pl-5">
        <li>Votre profil : nom, prénom, numéro de téléphone, adresse e-mail, photo.</li>
        <li>Si vous êtes fournisseur, toutes vos annonces, avec leurs photos.</li>
        <li>Vos conversations, avec leurs photos et messages vocaux.</li>
        <li>Vos demandes de location, vos favoris et vos notifications.</li>
      </ul>

      <h2 className="mt-8 text-xl font-semibold">Ce qui est conservé</h2>
      <ul className="mt-3 list-disc space-y-1 pl-5">
        <li>
          Les statistiques de fréquentation (vues d&apos;annonces, recherches), sans aucun lien avec
          vous : elles comptent des visites, elles ne disent plus qui.
        </li>
        <li>
          La trace de votre acceptation des conditions : un numéro de compte, une date et une
          version, sans nom ni téléphone, gardée pour la durée de prescription applicable.
        </li>
      </ul>

      <h2 className="mt-8 text-xl font-semibold">Vous ne pouvez plus vous connecter ?</h2>
      <p className="mt-3">
        Si vous avez perdu l&apos;accès à votre compte, créez un compte provisoire et écrivez à
        l&apos;équipe depuis la messagerie du site, en indiquant le numéro de téléphone du compte à
        supprimer. Nous vérifions la demande avant d&apos;agir, puis nous vous confirmons la
        suppression.
      </p>

      <p className="mt-10 text-sm text-foreground-muted">
        Voir aussi les{" "}
        <Link href="/conditions" className="underline underline-offset-2">
          conditions et la politique d&apos;utilisation
        </Link>
        .
      </p>
    </div>
  );
}
