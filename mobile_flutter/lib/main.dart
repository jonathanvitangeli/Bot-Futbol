import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';
void main() => runApp(const MyApp());
const API = 'http://10.0.2.2:8000';
class MyApp extends StatelessWidget { const MyApp({super.key}); @override Widget build(context)=>MaterialApp(home: Home()); }
class Home extends StatefulWidget { const Home({super.key}); @override State<Home> createState()=>_S(); }
class _S extends State<Home> {
  String out = 'Pulsa Predecir';
  Future<void> predict() async {
    final r = await http.post(Uri.parse('$API/predict/prob'),
      headers: {'Content-Type':'application/json'},
      body: jsonEncode({'home_team_id':1,'away_team_id':2,'league_id':39,'date':'2025-01-01'}));
    setState(()=> out = r.body);
  }
  @override Widget build(context)=>Scaffold(appBar: AppBar(title: const Text('Tipster IA')), body: Center(child: Column(mainAxisSize: MainAxisSize.min, children: [Text(out), SizedBox(height:12), ElevatedButton(onPressed: predict, child: const Text('Predecir'))])));
}
