import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/network/api_exception.dart';
import '../../core/theme/app_colors.dart';
import '../auth/session_controller.dart';
import '../catalog/catalog_controller.dart';

/// Supprimer son compte, pour de bon.
///
/// Les magasins d'applications l'exigent, et c'est la moindre des choses :
/// qui a pu créer un compte ici doit pouvoir l'effacer ici. L'écran dit
/// clairement ce qui part, et redemande le mot de passe : un téléphone
/// prêté ou resté ouvert ne doit pas suffire à tout effacer.
class DeleteAccountScreen extends ConsumerStatefulWidget {
  const DeleteAccountScreen({super.key});

  @override
  ConsumerState<DeleteAccountScreen> createState() =>
      _DeleteAccountScreenState();
}

class _DeleteAccountScreenState extends ConsumerState<DeleteAccountScreen> {
  static const unexpectedFailure =
      "Le compte n'a pas pu être supprimé. Réessayez dans un instant.";

  final _formKey = GlobalKey<FormState>();
  final _password = TextEditingController();
  bool _obscure = true;
  bool _understood = false;
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await ref
          .read(sessionProvider.notifier)
          .deleteAccount(password: _password.text);
      if (!mounted) return;
      // Les annonces du compte ont disparu du serveur : la liste gardée en
      // mémoire les montrerait encore.
      ref.invalidate(catalogProvider);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Votre compte a été supprimé.')),
      );
      context.go('/');
    } catch (error) {
      // Toute erreur rend la main : un écran figé sur « Suppression… »
      // obligerait à quitter l'application.
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = error is ApiException
            ? (error.fieldErrors['password']?.join(' ') ?? error.message)
            : unexpectedFailure;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final isSupplier = ref.watch(sessionProvider).isSupplier;

    return Scaffold(
      appBar: AppBar(title: const Text('Supprimer mon compte')),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 24, 20, 32),
          children: [
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppColors.dangerBg,
                borderRadius: BorderRadius.circular(12),
              ),
              child: const Text(
                'La suppression est définitive. Elle ne peut pas être annulée.',
                style: TextStyle(
                  color: AppColors.dangerFg,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
            const SizedBox(height: 20),
            Text(
              'Ce qui sera effacé',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            const _Point('Votre profil : nom, numéro de téléphone, photo.'),
            if (isSupplier)
              const _Point('Toutes vos annonces et leurs photos.'),
            const _Point('Vos conversations, avec leurs photos et vocaux.'),
            const _Point('Vos demandes, vos favoris et vos notifications.'),
            const SizedBox(height: 12),
            const Text(
              'Les statistiques de fréquentation restent, mais sans aucun lien '
              'avec vous : elles comptent des visites, elles ne disent plus qui.',
              style: TextStyle(fontSize: 13, color: AppColors.foregroundMuted),
            ),
            const SizedBox(height: 24),
            TextFormField(
              controller: _password,
              obscureText: _obscure,
              autofillHints: const [AutofillHints.password],
              decoration: InputDecoration(
                labelText: 'Votre mot de passe, pour confirmer',
                suffixIcon: IconButton(
                  onPressed: () => setState(() => _obscure = !_obscure),
                  tooltip: _obscure ? 'Afficher' : 'Masquer',
                  icon: Icon(
                    _obscure
                        ? Icons.visibility_outlined
                        : Icons.visibility_off_outlined,
                  ),
                ),
              ),
              validator: (value) => (value == null || value.isEmpty)
                  ? 'Mot de passe requis'
                  : null,
            ),
            const SizedBox(height: 12),
            CheckboxListTile(
              value: _understood,
              onChanged: _busy
                  ? null
                  : (value) => setState(() => _understood = value ?? false),
              contentPadding: EdgeInsets.zero,
              controlAffinity: ListTileControlAffinity.leading,
              title: const Text(
                "J'ai compris que tout sera effacé définitivement.",
              ),
            ),
            if (_error != null) ...[
              const SizedBox(height: 8),
              Text(_error!, style: const TextStyle(color: AppColors.dangerFg)),
            ],
            const SizedBox(height: 20),
            FilledButton(
              onPressed: _busy || !_understood ? null : _submit,
              style: FilledButton.styleFrom(
                backgroundColor: AppColors.danger600,
                foregroundColor: Colors.white,
                // Désactivé, il reste lisible : du rouge pâle sur rose, pas
                // du blanc sur un fond presque blanc.
                disabledBackgroundColor: AppColors.dangerBg,
                disabledForegroundColor: AppColors.dangerFg.withValues(alpha: 0.6),
              ),
              child: Text(
                _busy ? 'Suppression…' : 'Supprimer définitivement mon compte',
              ),
            ),
            const SizedBox(height: 8),
            TextButton(
              onPressed: _busy ? null : () => context.pop(),
              child: const Text('Garder mon compte'),
            ),
          ],
        ),
      ),
    );
  }
}

class _Point extends StatelessWidget {
  const _Point(this.text);

  final String text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Padding(
            padding: EdgeInsets.only(top: 7, right: 10),
            child: Icon(Icons.circle, size: 6, color: AppColors.dangerFg),
          ),
          Expanded(child: Text(text)),
        ],
      ),
    );
  }
}
