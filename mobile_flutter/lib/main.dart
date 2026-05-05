import 'dart:convert';

import 'package:flutter/foundation.dart' show TargetPlatform, defaultTargetPlatform, kIsWeb;
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

void main() => runApp(const MyApp());

String get apiBaseUrl {
  if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
    return 'http://10.0.2.2:8000';
  }
  return 'http://localhost:8000';
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Tipster IA',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF0F766E)),
        useMaterial3: true,
      ),
      home: const MatchesPage(),
    );
  }
}

class MatchesPage extends StatefulWidget {
  const MatchesPage({super.key});

  @override
  State<MatchesPage> createState() => _MatchesPageState();
}

class _MatchesPageState extends State<MatchesPage> {
  late Future<List<MatchCardData>> _matches;

  @override
  void initState() {
    super.initState();
    _matches = fetchTodayMatches();
  }

  Future<void> _reload() async {
    setState(() {
      _matches = fetchTodayMatches();
    });
    await _matches;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Partidos de hoy'),
        actions: [
          IconButton(
            tooltip: 'Actualizar',
            onPressed: _reload,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _reload,
        child: FutureBuilder<List<MatchCardData>>(
          future: _matches,
          builder: (context, snapshot) {
            if (snapshot.connectionState == ConnectionState.waiting) {
              return const Center(child: CircularProgressIndicator());
            }
            if (snapshot.hasError) {
              return _MessageState(
                icon: Icons.error_outline,
                text: snapshot.error.toString(),
              );
            }

            final matches = snapshot.data ?? [];
            if (matches.isEmpty) {
              return const _MessageState(
                icon: Icons.event_busy,
                text: 'No hay partidos disponibles para hoy.',
              );
            }

            return ListView.separated(
              padding: const EdgeInsets.all(16),
              itemCount: matches.length,
              separatorBuilder: (_, __) => const SizedBox(height: 10),
              itemBuilder: (context, index) {
                final match = matches[index];
                return MatchCard(
                  match: match,
                  onTap: () {
                    Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => MatchDetailPage(match: match),
                      ),
                    );
                  },
                );
              },
            );
          },
        ),
      ),
    );
  }
}

class MatchCard extends StatelessWidget {
  const MatchCard({super.key, required this.match, required this.onTap});

  final MatchCardData match;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
      child: InkWell(
        borderRadius: BorderRadius.circular(8),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      match.leagueName,
                      style: Theme.of(context).textTheme.labelLarge,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  const SizedBox(width: 8),
                  Text(match.timeLabel),
                ],
              ),
              const SizedBox(height: 12),
              TeamRow(name: match.homeTeam, logo: match.homeLogo),
              const SizedBox(height: 8),
              TeamRow(name: match.awayTeam, logo: match.awayLogo),
              const SizedBox(height: 12),
              Row(
                children: [
                  Icon(Icons.sports_soccer, size: 16, color: Colors.grey[700]),
                  const SizedBox(width: 6),
                  Expanded(
                    child: Text(
                      '${match.statusLabel} - ${match.roundLabel}',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ),
                  const Icon(Icons.chevron_right),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class MatchDetailPage extends StatelessWidget {
  const MatchDetailPage({super.key, required this.match});

  final MatchCardData match;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Probabilidades')),
      body: FutureBuilder<MatchPrediction>(
        future: fetchPrediction(match.id),
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return _MessageState(
              icon: Icons.error_outline,
              text: snapshot.error.toString(),
            );
          }

          final prediction = snapshot.data;
          if (prediction == null) {
            return const _MessageState(
              icon: Icons.analytics_outlined,
              text: 'No hay predicciones para este partido.',
            );
          }

          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Card(
                margin: EdgeInsets.zero,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        match.leagueName,
                        style: Theme.of(context).textTheme.labelLarge,
                      ),
                      const SizedBox(height: 12),
                      TeamRow(name: match.homeTeam, logo: match.homeLogo),
                      const SizedBox(height: 8),
                      TeamRow(name: match.awayTeam, logo: match.awayLogo),
                      const SizedBox(height: 12),
                      Text('${match.timeLabel} - ${match.statusLabel}'),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 16),
              ProbabilityBar(
                label: '${match.homeTeam} gana',
                value: prediction.homeWin,
              ),
              ProbabilityBar(label: 'Empate', value: prediction.draw),
              ProbabilityBar(
                label: '${match.awayTeam} gana',
                value: prediction.awayWin,
              ),
              if (prediction.underOver != null) ...[
                const SizedBox(height: 16),
                InfoTile(
                  icon: Icons.stacked_line_chart,
                  label: 'Goles',
                  value: prediction.underOver!,
                ),
              ],
              if (prediction.advice != null) ...[
                const SizedBox(height: 10),
                InfoTile(
                  icon: Icons.lightbulb_outline,
                  label: 'Sugerencia',
                  value: prediction.advice!,
                ),
              ],
            ],
          );
        },
      ),
    );
  }
}

class ProbabilityBar extends StatelessWidget {
  const ProbabilityBar({super.key, required this.label, required this.value});

  final String label;
  final int? value;

  @override
  Widget build(BuildContext context) {
    final percent = (value ?? 0).clamp(0, 100);

    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(child: Text(label)),
              Text(value == null ? 'Sin dato' : '$percent%'),
            ],
          ),
          const SizedBox(height: 8),
          ClipRRect(
            borderRadius: BorderRadius.circular(999),
            child: LinearProgressIndicator(
              minHeight: 10,
              value: percent / 100,
              backgroundColor: Colors.grey[200],
            ),
          ),
        ],
      ),
    );
  }
}

class InfoTile extends StatelessWidget {
  const InfoTile({
    super.key,
    required this.icon,
    required this.label,
    required this.value,
  });

  final IconData icon;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
      child: ListTile(
        leading: Icon(icon),
        title: Text(label),
        subtitle: Text(value),
      ),
    );
  }
}

class TeamRow extends StatelessWidget {
  const TeamRow({super.key, required this.name, this.logo});

  final String name;
  final String? logo;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        TeamLogo(url: logo),
        const SizedBox(width: 10),
        Expanded(
          child: Text(
            name,
            style: Theme.of(context).textTheme.titleMedium,
            overflow: TextOverflow.ellipsis,
          ),
        ),
      ],
    );
  }
}

class TeamLogo extends StatelessWidget {
  const TeamLogo({super.key, this.url});

  final String? url;

  @override
  Widget build(BuildContext context) {
    if (url == null || url!.isEmpty) {
      return const CircleAvatar(radius: 16, child: Icon(Icons.shield, size: 18));
    }
    return CircleAvatar(
      radius: 16,
      backgroundColor: Colors.white,
      backgroundImage: NetworkImage(url!),
    );
  }
}

class _MessageState extends StatelessWidget {
  const _MessageState({required this.icon, required this.text});

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      children: [
        SizedBox(height: MediaQuery.of(context).size.height * 0.24),
        Icon(icon, size: 44),
        const SizedBox(height: 12),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 28),
          child: Text(text, textAlign: TextAlign.center),
        ),
      ],
    );
  }
}

class MatchCardData {
  MatchCardData({
    required this.id,
    required this.leagueName,
    required this.roundLabel,
    required this.homeTeam,
    required this.awayTeam,
    required this.statusLabel,
    required this.timeLabel,
    this.homeLogo,
    this.awayLogo,
  });

  final int id;
  final String leagueName;
  final String roundLabel;
  final String homeTeam;
  final String awayTeam;
  final String statusLabel;
  final String timeLabel;
  final String? homeLogo;
  final String? awayLogo;

  factory MatchCardData.fromJson(Map<String, dynamic> json) {
    final league = json['league'] as Map<String, dynamic>? ?? {};
    final home = json['home_team'] as Map<String, dynamic>? ?? {};
    final away = json['away_team'] as Map<String, dynamic>? ?? {};
    final status = json['status'] as Map<String, dynamic>? ?? {};

    return MatchCardData(
      id: json['match_id'] as int,
      leagueName: league['name'] as String? ?? 'Liga sin dato',
      roundLabel: league['round'] as String? ?? 'Ronda sin dato',
      homeTeam: home['name'] as String? ?? 'Local',
      awayTeam: away['name'] as String? ?? 'Visitante',
      homeLogo: home['logo'] as String?,
      awayLogo: away['logo'] as String?,
      statusLabel: status['long'] as String? ?? 'Programado',
      timeLabel: _timeFromIso(json['date'] as String?),
    );
  }
}

class MatchPrediction {
  MatchPrediction({
    required this.homeWin,
    required this.draw,
    required this.awayWin,
    this.underOver,
    this.advice,
  });

  final int? homeWin;
  final int? draw;
  final int? awayWin;
  final String? underOver;
  final String? advice;

  factory MatchPrediction.fromJson(Map<String, dynamic> json) {
    final probabilities =
        json['probabilities'] as Map<String, dynamic>? ?? {};

    return MatchPrediction(
      homeWin: probabilities['home_win'] as int?,
      draw: probabilities['draw'] as int?,
      awayWin: probabilities['away_win'] as int?,
      underOver: json['under_over'] as String?,
      advice: json['advice'] as String?,
    );
  }
}

Future<List<MatchCardData>> fetchTodayMatches() async {
  final response = await http.get(Uri.parse('$apiBaseUrl/matches/today'));
  final payload = jsonDecode(response.body) as Map<String, dynamic>;

  if (response.statusCode >= 400 || payload['ok'] != true) {
    throw Exception(payload['error'] ?? 'No se pudieron cargar los partidos');
  }

  final matches = payload['matches'] as List<dynamic>? ?? [];
  return matches
      .map((item) => MatchCardData.fromJson(item as Map<String, dynamic>))
      .toList();
}

Future<MatchPrediction> fetchPrediction(int matchId) async {
  final response = await http.get(
    Uri.parse('$apiBaseUrl/matches/$matchId/probabilities'),
  );
  final payload = jsonDecode(response.body) as Map<String, dynamic>;

  if (response.statusCode >= 400 || payload['ok'] != true) {
    throw Exception(payload['error'] ?? 'No se pudo cargar la prediccion');
  }

  return MatchPrediction.fromJson(payload);
}

String _timeFromIso(String? value) {
  if (value == null || value.isEmpty) {
    return 'Hora sin dato';
  }
  final parsed = DateTime.tryParse(value);
  if (parsed == null) {
    return 'Hora sin dato';
  }
  final local = parsed.toLocal();
  final hour = local.hour.toString().padLeft(2, '0');
  final minute = local.minute.toString().padLeft(2, '0');
  return '$hour:$minute';
}
